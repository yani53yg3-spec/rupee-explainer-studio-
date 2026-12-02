#!/usr/bin/env python3
"""
Rupee Explainer Studio — Main CLI Entry Point
==============================================

Orchestrates the full pipeline: TTS → Audio Prepare → (Agent writes storyboard) → Audio Mix → Render

Usage:
  # From audio file:
  python run.py --audio my_voice.mp3 --project ./projects/my_episode

  # From script text:
  python run.py --script my_script.txt --project ./projects/my_episode

  # Two-phase workflow (for agent-driven storyboarding):
  python run.py prepare --audio my_voice.mp3 --project ./projects/my_episode
  # ... AI agent writes episode.html + sfx_cues.json ...
  python run.py render --project ./projects/my_episode

  # Quick preview after writing episode.html:
  python run.py preview --project ./projects/my_episode

  # Full automatic (if episode.html already exists):
  python run.py render --project ./projects/my_episode --fps 30
"""

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import time

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = os.path.join(ROOT_DIR, "engine")

# Use the same Python interpreter we're running under
PYTHON = sys.executable
NODE = "node"


def detect_duration(project_dir, default=15.0):
    """Detect episode duration from timeline.json or episode.html."""
    files = find_project_files(project_dir)
    if os.path.exists(files["timeline"]):
        with open(files["timeline"], "r", encoding="utf-8") as f:
            dur = json.load(f).get("duration_sec")
            if dur:
                return float(dur)
    if os.path.exists(files["episode"]):
        with open(files["episode"], "r", encoding="utf-8") as f:
            m = re.search(r"EPISODE_DURATION\s*=\s*([0-9]+(?:\.[0-9]+)?)", f.read())
            if m:
                return float(m.group(1))
    return default


def ensure_node_ready():
    """Verify Node.js and npm packages are installed before rendering."""
    if not shutil.which(NODE):
        raise SystemExit("ERROR: 'node' not found on PATH. Install Node.js 18+ first.")
    pw_dir = os.path.join(ROOT_DIR, "node_modules", "playwright-core")
    if not os.path.isdir(pw_dir):
        raise SystemExit("ERROR: Node dependencies missing. Run 'npm install' in the repo root first.")


def find_project_files(project_dir):
    """Return dict of key file paths in a project directory."""
    return {
        "episode": os.path.join(project_dir, "episode.html"),
        "sfx_cues": os.path.join(project_dir, "sfx_cues.json"),
        "clean_voice": os.path.join(project_dir, "clean_voice.wav"),
        "clean_mp3": os.path.join(project_dir, "clean_voice.mp3"),
        "timeline": os.path.join(project_dir, "timeline.json"),
        "mixed_audio": os.path.join(project_dir, "mixed_audio.wav"),
        "output_mp4": os.path.join(project_dir, "final_video.mp4"),
        "thumbnail": os.path.join(project_dir, "thumbnail.png"),
        "raw_voice": os.path.join(project_dir, "raw_voice.wav"),
        "metadata": os.path.join(project_dir, "metadata.json"),
    }


def step_tts(script_path, project_dir, voice="", engine="edge", rate="+8%", pitch="+4Hz"):
    """Step 0: Convert script text to raw voiceover using TTS."""
    print("\n" + "=" * 60)
    print("STEP 0: Generating voiceover from script (TTS)")
    print("=" * 60)

    raw_voice = os.path.join(project_dir, "raw_voice.wav")
    cmd = [
        PYTHON, os.path.join(ENGINE_DIR, "tts.py"),
        "--script", script_path,
        "--out", raw_voice,
        "--engine", engine,
        "--rate", rate,
        "--pitch", pitch,
    ]
    if voice:
        cmd.extend(["--voice", voice])

    subprocess.run(cmd, check=True)
    return raw_voice


def step_prepare(input_audio, project_dir, raw_voice=False):
    """Step 1: Clean, master & align audio (or passthrough studio audio if raw_voice=True)."""
    print("\n" + "=" * 60)
    if raw_voice:
        print("STEP 1: Preserving studio audio untouched + Whisper alignment")
    else:
        print("STEP 1: Cleaning & mastering audio (RNNoise + Whisper alignment)")
    print("=" * 60)

    cmd = [
        PYTHON, os.path.join(ENGINE_DIR, "audio_pipeline.py"),
        "--mode", "prepare",
        "--input", os.path.abspath(input_audio),
        "--outdir", os.path.abspath(project_dir),
    ]
    if raw_voice:
        cmd.append("--raw-voice")
    subprocess.run(cmd, check=True)


def step_preview(project_dir, width=1920, height=1080):
    """Step 2.5: Generate PNG previews + thumbnail for QA."""
    print("\n" + "=" * 60)
    print("STEP 2.5: Generating preview PNGs + thumbnail")
    print("=" * 60)

    episode = os.path.join(project_dir, "episode.html")
    if not os.path.exists(episode):
        print("ERROR: episode.html not found. Have your AI agent create it first!")
        print(f"  Expected at: {os.path.abspath(episode)}")
        return False

    ensure_node_ready()
    subprocess.run([
        NODE, os.path.join(ENGINE_DIR, "render_engine.mjs"),
        "--episode", episode,
        "--out", project_dir,
        "--width", str(width),
        "--height", str(height),
        "--previews", "auto",
        "--thumb",
    ], check=True)

    print(f"\nPreviews saved to: {os.path.abspath(os.path.join(project_dir, 'previews'))}")
    print(f"Thumbnail saved to: {os.path.abspath(os.path.join(project_dir, 'thumbnail.png'))}")
    return True


def step_mix(project_dir):
    """Step 3: Mix voiceover + groove + SFX."""
    print("\n" + "=" * 60)
    print("STEP 3: Mixing finance Foley SFX + documentary groove")
    print("=" * 60)

    files = find_project_files(project_dir)
    cmd = [
        PYTHON, os.path.join(ENGINE_DIR, "audio_pipeline.py"),
        "--mode", "mix",
        "--outdir", os.path.abspath(project_dir),
    ]

    if os.path.exists(files["clean_voice"]):
        cmd.extend(["--voice", files["clean_voice"]])

    if os.path.exists(files["sfx_cues"]):
        cmd.extend(["--cues", files["sfx_cues"]])
    else:
        print("WARNING: sfx_cues.json not found — mixing without SFX cues")

    duration = detect_duration(project_dir)
    cmd.extend(["--duration", str(duration)])

    subprocess.run(cmd, check=True)


def step_render(project_dir, fps=30, crf=17, workers=0, width=1920, height=1080):
    """Step 4: Render final MP4."""
    print("\n" + "=" * 60)
    print(f"STEP 4: Rendering final {width}x{height} MP4 (parallel Chromium → FFmpeg)")
    print("=" * 60)

    files = find_project_files(project_dir)

    if not os.path.exists(files["episode"]):
        print("ERROR: episode.html not found!")
        return False

    ensure_node_ready()
    duration = detect_duration(project_dir)

    cmd = [
        NODE, os.path.join(ENGINE_DIR, "render_engine.mjs"),
        "--episode", files["episode"],
        "--out", files["output_mp4"],
        "--duration", str(duration),
        "--fps", str(fps),
        "--width", str(width),
        "--height", str(height),
        "--crf", str(crf),
    ]

    if workers > 0:
        cmd.extend(["--workers", str(workers)])

    if os.path.exists(files["mixed_audio"]):
        cmd.extend(["--audio", files["mixed_audio"]])
    elif os.path.exists(files["clean_voice"]):
        cmd.extend(["--audio", files["clean_voice"]])
        print("NOTE: Using clean_voice.wav (no mixed audio found)")

    subprocess.run(cmd, check=True)

    print(f"\n{'=' * 60}")
    print(f"DONE! Final video: {os.path.abspath(files['output_mp4'])}")
    print(f"Thumbnail: {os.path.abspath(files['thumbnail'])}")
    print(f"{'=' * 60}")
    return True


def cmd_doctor(_args):
    """Subcommand: verify system dependencies."""
    print("=" * 60)
    print("Rupee Explainer Studio — Environment Check")
    print("=" * 60)
    ok = True

    for tool in ["ffmpeg", "ffprobe", "node", "npm"]:
        path = shutil.which(tool)
        status = f"OK ({path})" if path else "MISSING"
        if not path:
            ok = False
        print(f"  [{tool:14s}] {status}")

    py_pkgs = ["numpy", "scipy", "faster_whisper", "edge_tts"]
    for pkg in py_pkgs:
        found = importlib.util.find_spec(pkg) is not None
        print(f"  [{pkg:14s}] {'OK' if found else 'MISSING (pip install -r requirements.txt)'}")
        if not found:
            ok = False

    pw_ok = os.path.isdir(os.path.join(ROOT_DIR, "node_modules", "playwright-core"))
    print(f"  [{'playwright':14s}] {'OK' if pw_ok else 'MISSING (run npm install)'}")
    if not pw_ok:
        ok = False

    chrome_paths = [
        os.environ.get("CHROME_PATH", ""),
        os.environ.get("PUPPETEER_EXECUTABLE_PATH", ""),
        os.environ.get("FLOW_MCP_CHROME", ""),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Google\Chrome\Application\chrome.exe"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
    ]
    browser = next((p for p in chrome_paths if p and os.path.exists(p)), None)
    print(f"  [{'chrome/edge':14s}] {'OK (' + browser + ')' if browser else 'MISSING (set CHROME_PATH)'}")
    if not browser:
        ok = False

    print("=" * 60)
    print("ALL CHECKS PASSED! Ready to create videos." if ok else "Some dependencies are missing. Install them and re-run.")
    sys.exit(0 if ok else 1)


def wait_for_storyboard(project_dir, timeout=0):
    """Wait for the AI agent to create episode.html."""
    files = find_project_files(project_dir)
    if os.path.exists(files["episode"]):
        return True

    print("\n" + "=" * 60)
    print("STEP 2: Waiting for AI agent to write episode.html storyboard")
    print("=" * 60)
    print(f"\nProject directory: {project_dir}")
    print(f"Timeline: {files['timeline']}")
    print(f"\nPlease have your AI agent (Antigravity, Claude Code, Codex, etc.)")
    print(f"read the skill instructions and create:")
    print(f"  1. {files['episode']}")
    print(f"  2. {files['sfx_cues']}")
    print(f"\nWaiting for episode.html to appear...")

    if timeout <= 0:
        # Just inform and exit
        print("\nRun 'python run.py render --project <dir>' once the storyboard is ready.")
        return False

    start = time.time()
    while not os.path.exists(files["episode"]):
        if timeout > 0 and (time.time() - start) > timeout:
            print(f"\nTimeout ({timeout}s) — episode.html not found.")
            return False
        time.sleep(2)

    print("Found episode.html!")
    return True


def _resolve_dimensions(args):
    if getattr(args, "short", False):
        return 1080, 1920
    return getattr(args, "width", 1920), getattr(args, "height", 1080)


def cmd_prepare(args):
    """Subcommand: prepare audio only."""
    os.makedirs(args.project, exist_ok=True)

    if args.script:
        raw = step_tts(args.script, args.project, args.voice, args.tts_engine, args.rate, args.pitch)
        step_prepare(raw, args.project, raw_voice=getattr(args, "raw_voice", False))
    elif args.audio:
        step_prepare(args.audio, args.project, raw_voice=getattr(args, "raw_voice", False))
    else:
        print("ERROR: Provide --audio or --script")
        sys.exit(1)

    print(f"\nAudio prepared! Now have your AI agent write the storyboard.")
    print(f"Then run: python run.py render --project {args.project}")


def cmd_preview(args):
    """Subcommand: generate previews."""
    w, h = _resolve_dimensions(args)
    step_preview(args.project, width=w, height=h)


def cmd_render(args):
    """Subcommand: mix audio + render video."""
    if not os.path.exists(os.path.join(args.project, "episode.html")):
        print("ERROR: episode.html not found in project directory!")
        print(f"  Expected at: {os.path.join(args.project, 'episode.html')}")
        print(f"\nCreate it first, or run 'python run.py prepare' to set up audio.")
        sys.exit(1)

    w, h = _resolve_dimensions(args)
    step_preview(args.project, width=w, height=h)
    step_mix(args.project)
    step_render(args.project, args.fps, args.crf, args.workers, width=w, height=h)


def cmd_upload(args):
    """Subcommand: upload & schedule final video to YouTube and/or Instagram."""
    files = find_project_files(args.project)
    if not os.path.exists(files["output_mp4"]):
        print(f"ERROR: final_video.mp4 not found at {files['output_mp4']}")
        sys.exit(1)

    platform = getattr(args, "platform", "youtube")

    if platform in ("youtube", "both"):
        cmd = [
            PYTHON, os.path.join(ENGINE_DIR, "youtube_upload.py"),
            "--video", files["output_mp4"],
        ]
        if os.path.exists(files["metadata"]):
            cmd.extend(["--meta", files["metadata"]])
        if args.title:
            cmd.extend(["--title", args.title])
        if args.description:
            cmd.extend(["--description", args.description])
        if args.tags:
            cmd.extend(["--tags", args.tags])
        if args.privacy:
            cmd.extend(["--privacy", args.privacy])
        if args.schedule:
            cmd.extend(["--schedule", args.schedule])
        subprocess.run(cmd, check=True)

    if platform in ("instagram", "both"):
        ig_cmd = [
            PYTHON, os.path.join(ENGINE_DIR, "instagram_upload.py"),
            "--video", files["output_mp4"],
        ]
        if os.path.exists(files["metadata"]):
            ig_cmd.extend(["--meta", files["metadata"]])
        if getattr(args, "caption", ""):
            ig_cmd.extend(["--caption", args.caption])
        if getattr(args, "video_url", ""):
            ig_cmd.extend(["--video-url", args.video_url])
        subprocess.run(ig_cmd, check=True)


def cmd_full(args):
    """Full pipeline: TTS → prepare → wait → preview → mix → render."""
    os.makedirs(args.project, exist_ok=True)

    # Step 0/1: Get audio ready
    if args.script:
        raw = step_tts(args.script, args.project, args.voice, args.tts_engine, args.rate, args.pitch)
        step_prepare(raw, args.project, raw_voice=getattr(args, "raw_voice", False))
    elif args.audio:
        step_prepare(args.audio, args.project, raw_voice=getattr(args, "raw_voice", False))
    else:
        print("ERROR: Provide --audio or --script")
        sys.exit(1)

    # Step 2: Wait for storyboard
    if not wait_for_storyboard(args.project, timeout=args.wait_timeout):
        return

    # Steps 3-4: Mix and render
    w, h = _resolve_dimensions(args)
    step_preview(args.project, width=w, height=h)
    step_mix(args.project)
    step_render(args.project, args.fps, args.crf, args.workers, width=w, height=h)


def main():
    parser = argparse.ArgumentParser(
        description="Rupee Explainer Studio — Generate @PaisaDecodeHQ-style animated finance explainer videos",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run.py prepare --audio voice.mp3 --project ./projects/my_ep
  python run.py render --project ./projects/my_ep
  python run.py --audio voice.mp3 --project ./projects/my_ep --wait-timeout 3600
  python run.py --script script.txt --project ./projects/my_ep
        """,
    )

    subparsers = parser.add_subparsers(dest="command")

    # Default (full pipeline) — also works without subcommand
    parser.add_argument("--audio", help="Input audio file (.mp3, .aac, .wav, .m4a)")
    parser.add_argument("--script", help="Input script text file (.txt)")
    parser.add_argument("--project", default="./projects/output", help="Project output directory")
    parser.add_argument("--voice", default="", help="TTS voice name")
    parser.add_argument("--tts-engine", choices=["edge", "gemini"], default="edge")
    parser.add_argument("--rate", default="+8%", help="TTS speaking rate")
    parser.add_argument("--pitch", default="+4Hz", help="TTS pitch adjustment")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--crf", type=int, default=17)
    parser.add_argument("--workers", type=int, default=0, help="Chromium render workers (0=auto)")
    parser.add_argument("--wait-timeout", type=int, default=0, help="Seconds to wait for episode.html (0=don't wait)")
    parser.add_argument("--raw-voice", action="store_true", help="Preserve studio audio untouched (skip denoise & pitch-shift)")
    parser.add_argument("--short", action="store_true", help="Render in 1080x1920 vertical YouTube Shorts format")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)

    # Subcommand: prepare
    p_prep = subparsers.add_parser("prepare", help="Clean & master audio only")
    p_prep.add_argument("--audio", help="Input audio file")
    p_prep.add_argument("--script", help="Input script text file")
    p_prep.add_argument("--project", default="./projects/output", help="Project directory")
    p_prep.add_argument("--voice", default="")
    p_prep.add_argument("--tts-engine", choices=["edge", "gemini"], default="edge")
    p_prep.add_argument("--rate", default="+8%")
    p_prep.add_argument("--pitch", default="+4Hz")
    p_prep.add_argument("--raw-voice", action="store_true", help="Preserve studio audio untouched (skip denoise & pitch-shift)")

    # Subcommand: preview
    p_prev = subparsers.add_parser("preview", help="Generate preview PNGs + thumbnail")
    p_prev.add_argument("--project", default="./projects/output")
    p_prev.add_argument("--short", action="store_true", help="1080x1920 vertical YouTube Shorts format")
    p_prev.add_argument("--width", type=int, default=1920)
    p_prev.add_argument("--height", type=int, default=1080)

    # Subcommand: render
    p_rend = subparsers.add_parser("render", help="Mix audio + render final MP4")
    p_rend.add_argument("--project", default="./projects/output")
    p_rend.add_argument("--fps", type=int, default=30)
    p_rend.add_argument("--crf", type=int, default=17)
    p_rend.add_argument("--workers", type=int, default=0)
    p_rend.add_argument("--short", action="store_true", help="1080x1920 vertical YouTube Shorts format")
    p_rend.add_argument("--width", type=int, default=1920)
    p_rend.add_argument("--height", type=int, default=1080)

    # Subcommand: upload
    p_up = subparsers.add_parser("upload", help="Upload & schedule final_video.mp4 to YouTube and/or Instagram")
    p_up.add_argument("--project", required=True, help="Project directory")
    p_up.add_argument("--platform", choices=["youtube", "instagram", "both"], default="youtube")
    p_up.add_argument("--title", default="", help="Override title from metadata.json")
    p_up.add_argument("--description", default="", help="Override description from metadata.json")
    p_up.add_argument("--tags", default="", help="Comma-separated tags")
    p_up.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    p_up.add_argument("--schedule", default="", help="ISO-8601 publishAt timestamp (YouTube)")
    p_up.add_argument("--caption", default="", help="Override Instagram Reel caption")
    p_up.add_argument("--video-url", default="", help="Optional pre-hosted HTTPS MP4 URL for Instagram")

    # Subcommand: doctor
    subparsers.add_parser("doctor", help="Check FFmpeg, Node, Python packages, and Chrome")

    args = parser.parse_args()

    if args.command == "doctor":
        cmd_doctor(args)
    elif args.command == "prepare":
        cmd_prepare(args)
    elif args.command == "preview":
        cmd_preview(args)
    elif args.command == "render":
        cmd_render(args)
    elif args.command == "upload":
        cmd_upload(args)
    elif args.audio or args.script:
        cmd_full(args)
    else:
        parser.print_help()
        print("\n\nQuick start:")
        print("  python run.py prepare --audio voice.mp3 --project ./projects/my_episode")
        print("  # Have your AI agent write episode.html + sfx_cues.json")
        print("  python run.py render --project ./projects/my_episode")


if __name__ == "__main__":
    main()
