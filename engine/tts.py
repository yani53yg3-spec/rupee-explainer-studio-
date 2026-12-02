"""
Text-to-Speech wrapper for Rupee Explainer Studio
==================================================

Converts a script text file into 48kHz studio WAV using Edge TTS (free)
or Gemini TTS (expressive Hinglish, style presets, dual-speaker, budget-guarded).

Usage:
  py -3.12 engine/tts.py --script script.txt --out ./my_project/raw_voice.wav
  py -3.12 engine/tts.py --script script.txt --out ./my_project/raw_voice.wav --engine gemini --style energetic --speed 1.15
  py -3.12 engine/tts.py --script dialogue.txt --out ./my_project/raw_voice.wav --engine gemini --speakers "Host1=Puck,Host2=Kore"
"""

import argparse
import asyncio
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

ENGINE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(ENGINE_DIR)
USAGE_FILE = os.path.join(ENGINE_DIR, ".tts_usage.json")
CACHE_DIR = os.path.join(ENGINE_DIR, ".tts_cache")

EDGE_VOICES = {
    "male_hi": "hi-IN-MadhurNeural",
    "female_hi": "hi-IN-SwaraNeural",
    "male_en": "en-IN-PrabhatNeural",
    "female_en": "en-IN-NeerjaNeural",
}
DEFAULT_VOICE = EDGE_VOICES["male_hi"]

STYLE_PRESETS = {
    "energetic": (
        "Speak in a brisk, energetic, engaging Indian Hinglish YouTube Shorts presenter voice. "
        "Keep pacing lively (~1.15x), crisp pauses, clear pronunciation of both Hindi and English finance terms."
    ),
    "documentary": (
        "Speak in a crisp, confident, modern Indian documentary narrator style (Vox/Bloomberg tone). "
        "Clear Hinglish articulation, steady engaging rhythm, zero robotic pauses."
    ),
    "conversational": (
        "Speak in a natural, fast-paced, curious Indian Hinglish dialogue between two friends discussing money. "
        "Sound human, expressive, and engaging."
    ),
}


def load_env():
    """Load key=value pairs from .env in repo root or engine/ if present."""
    for candidate in [os.path.join(ROOT_DIR, ".env"), os.path.join(ENGINE_DIR, ".env")]:
        if os.path.exists(candidate):
            with open(candidate, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


# ---------------------------------------------------------------------------
# Edge TTS (default — free, no API key)
# ---------------------------------------------------------------------------
async def _edge_tts_generate(text: str, out_path: str, voice: str, rate: str = "+8%", pitch: str = "+4Hz"):
    """Generate speech with edge-tts and convert to 48kHz mono WAV."""
    try:
        import edge_tts
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "edge-tts"])
        import edge_tts

    mp3_tmp = out_path.replace(".wav", "_tmp_tts.mp3")
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    await communicate.save(mp3_tmp)

    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", mp3_tmp,
        "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", out_path,
    ], check=True)

    os.remove(mp3_tmp)
    print(f"Edge TTS ({voice}) -> {out_path}", flush=True)


def edge_tts_generate(text: str, out_path: str, voice: str = DEFAULT_VOICE, rate: str = "+8%", pitch: str = "+4Hz"):
    asyncio.run(_edge_tts_generate(text, out_path, voice, rate, pitch))


# ---------------------------------------------------------------------------
# Budget Guard & Cache for Gemini TTS (prevents duplicate/runaway calls)
# ---------------------------------------------------------------------------
def _check_project_lock(out_path: str, force: bool):
    if os.path.exists(out_path) and not force:
        raise SystemExit(
            f"AUDIO LOCK: {out_path} already exists! "
            "Skipping Gemini TTS to avoid re-billing (use --force only if you want a new take)."
        )


def _record_usage(char_count: int):
    today = datetime.date.today().isoformat()
    usage = {}
    if os.path.exists(USAGE_FILE):
        try:
            with open(USAGE_FILE, "r", encoding="utf-8") as f:
                usage = json.load(f)
        except Exception:
            usage = {}

    day_data = usage.get(today, {"calls": 0, "chars": 0})
    day_data["calls"] += 1
    day_data["chars"] += char_count
    usage[today] = day_data
    with open(USAGE_FILE, "w", encoding="utf-8") as f:
        json.dump(usage, f, indent=2)
    print(f"Gemini TTS call #{day_data['calls']} today ({char_count} chars)", flush=True)


# ---------------------------------------------------------------------------
# Gemini TTS (style-prompted, dual-speaker capable, cached, speed-controlled)
# ---------------------------------------------------------------------------
def gemini_tts_generate(
    text: str,
    out_path: str,
    voice: str = "Puck",
    style: str = "energetic",
    speed: float = 1.0,
    speakers: str = "",
    force: bool = False,
):
    """Generate speech using Google Gemini TTS API with caching & per-project lock."""
    load_env()
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("GEMINI_API_KEY not set in environment or .env!")

    _check_project_lock(out_path, force)

    style_instr = STYLE_PRESETS.get(style, style).strip()
    cache_key = hashlib.sha256(f"{text}|{voice}|{style_instr}|{speed}|{speakers}".encode("utf-8")).hexdigest()[:16]
    os.makedirs(CACHE_DIR, exist_ok=True)
    cached_wav = os.path.join(CACHE_DIR, f"{cache_key}.wav")

    if os.path.exists(cached_wav):
        shutil.copy2(cached_wav, out_path)
        print(f"Gemini TTS (CACHE HIT — 0 API cost!) -> {out_path}", flush=True)
        return

    _record_usage(len(text))

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "google-genai"])
        from google import genai
        from google.genai import types

    client = genai.Client(api_key=api_key)
    prompt_text = f"{style_instr}\n\nScript:\n{text}" if style_instr else text

    # Multi-speaker support if --speakers is passed (e.g. "Host1=Puck,Host2=Kore")
    if speakers:
        speaker_configs = []
        for pair in speakers.split(","):
            if "=" not in pair:
                continue
            sp_name, sp_voice = [x.strip() for x in pair.split("=", 1)]
            speaker_configs.append(
                types.SpeakerVoiceConfig(
                    speaker=sp_name,
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=sp_voice)
                    ),
                )
            )
        speech_cfg = types.SpeechConfig(
            multi_speaker_voice_config=types.MultiSpeakerVoiceConfig(speaker_voice_configs=speaker_configs)
        )
    else:
        speech_cfg = types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
            )
        )

    response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=prompt_text,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=speech_cfg,
        ),
    )

    pcm_tmp = out_path.replace(".wav", "_tmp_gemini.pcm")
    with open(pcm_tmp, "wb") as f:
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                f.write(part.inline_data.data)

    # Clean conversion to 48kHz WAV (+ optional atempo speed-up with zero denoising/EQ)
    af_args = []
    if abs(speed - 1.0) > 0.01:
        tempo = max(0.5, min(2.0, float(speed)))
        af_args = ["-af", f"atempo={tempo:.3f}"]

    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", pcm_tmp,
        *af_args,
        "-ar", "48000", "-c:a", "pcm_s16le", out_path,
    ], check=True)

    os.remove(pcm_tmp)
    shutil.copy2(out_path, cached_wav)
    print(f"Gemini TTS ({speakers or voice}, speed={speed}x) -> {out_path}", flush=True)


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Generate voiceover from script text")
    ap.add_argument("--script", required=True, help="Path to .txt script file")
    ap.add_argument("--out", required=True, help="Output .wav path")
    ap.add_argument("--engine", choices=["edge", "gemini"], default="edge")
    ap.add_argument("--voice", default="", help="Voice name (default: hi-IN-MadhurNeural for edge, Puck for gemini)")
    ap.add_argument("--style", default="energetic", help="Gemini style preset (energetic|documentary|conversational) or custom text")
    ap.add_argument("--speed", type=float, default=1.15, help="Clean tempo multiplier for Gemini TTS (e.g. 1.15 or 1.25)")
    ap.add_argument("--speakers", default="", help="Dual-speaker mapping, e.g. 'Host1=Puck,Host2=Kore'")
    ap.add_argument("--force", action="store_true", help="Overwrite existing output audio (calls Gemini API again)")
    ap.add_argument("--rate", default="+8%", help="Speaking rate adjustment (edge only)")
    ap.add_argument("--pitch", default="+4Hz", help="Pitch adjustment (edge only)")
    args = ap.parse_args()

    with open(args.script, "r", encoding="utf-8") as f:
        text = f.read().strip()

    if not text:
        raise SystemExit("Script file is empty!")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)

    if args.engine == "gemini":
        gemini_tts_generate(
            text,
            args.out,
            voice=args.voice or "Puck",
            style=args.style,
            speed=args.speed,
            speakers=args.speakers,
            force=args.force,
        )
    else:
        edge_tts_generate(text, args.out, voice=args.voice or DEFAULT_VOICE, rate=args.rate, pitch=args.pitch)


if __name__ == "__main__":
    main()
