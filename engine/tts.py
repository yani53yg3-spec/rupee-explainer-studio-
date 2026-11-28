"""
Text-to-Speech wrapper for Rupee Explainer Studio
==================================================

Converts a script text file into voiceover WAV using Edge TTS (free, no API key).
Optionally supports Gemini TTS if GEMINI_API_KEY is set.

Usage:
  py -3.12 engine/tts.py --script script.txt --out ./my_project/raw_voice.wav
  py -3.12 engine/tts.py --script script.txt --out ./my_project/raw_voice.wav --voice hi-IN-SwaraNeural
  py -3.12 engine/tts.py --script script.txt --out ./my_project/raw_voice.wav --engine gemini
"""

import argparse
import asyncio
import os
import subprocess
import sys

# ---------------------------------------------------------------------------
# Edge TTS (default — free, no API key, great Hindi/Hinglish voices)
# ---------------------------------------------------------------------------
EDGE_VOICES = {
    "male_hi": "hi-IN-MadhurNeural",
    "female_hi": "hi-IN-SwaraNeural",
    "male_en": "en-IN-PrabhatNeural",
    "female_en": "en-IN-NeerjaNeural",
}

DEFAULT_VOICE = EDGE_VOICES["male_hi"]  # Excited Hinglish male presenter


async def _edge_tts_generate(text: str, out_path: str, voice: str, rate: str = "+8%", pitch: str = "+4Hz"):
    """Generate speech with edge-tts and convert to 48kHz mono WAV."""
    try:
        import edge_tts
    except ImportError:
        print("Installing edge-tts...", flush=True)
        subprocess.check_call([sys.executable, "-m", "pip", "install", "edge-tts"])
        import edge_tts

    mp3_tmp = out_path.replace(".wav", "_tmp_tts.mp3")
    communicate = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    await communicate.save(mp3_tmp)

    # Convert to 48kHz mono WAV (render engine expects this)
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
# Gemini TTS (optional — requires GEMINI_API_KEY)
# ---------------------------------------------------------------------------
def gemini_tts_generate(text: str, out_path: str, voice: str = "Kore"):
    """Generate speech using Google Gemini API (requires GEMINI_API_KEY env var)."""
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        raise SystemExit("GEMINI_API_KEY not set. Use --engine edge (default) or set the env var.")

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "google-genai"])
        from google import genai
        from google.genai import types

    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=text,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice)
                )
            ),
        ),
    )

    pcm_tmp = out_path.replace(".wav", "_tmp_gemini.pcm")
    with open(pcm_tmp, "wb") as f:
        for part in response.candidates[0].content.parts:
            if part.inline_data:
                f.write(part.inline_data.data)

    # Convert raw PCM to 48kHz mono WAV
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", pcm_tmp,
        "-ar", "48000", "-c:a", "pcm_s16le", out_path,
    ], check=True)

    os.remove(pcm_tmp)
    print(f"Gemini TTS ({voice}) -> {out_path}", flush=True)


# ---------------------------------------------------------------------------
# CLI Entry Point
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Generate voiceover from script text")
    ap.add_argument("--script", required=True, help="Path to .txt script file")
    ap.add_argument("--out", required=True, help="Output .wav path")
    ap.add_argument("--engine", choices=["edge", "gemini"], default="edge")
    ap.add_argument("--voice", default="", help="Voice name (default: hi-IN-MadhurNeural for edge, Kore for gemini)")
    ap.add_argument("--rate", default="+8%", help="Speaking rate adjustment (edge only)")
    ap.add_argument("--pitch", default="+4Hz", help="Pitch adjustment (edge only)")
    args = ap.parse_args()

    with open(args.script, "r", encoding="utf-8") as f:
        text = f.read().strip()

    if not text:
        raise SystemExit("Script file is empty!")

    os.makedirs(os.path.dirname(os.path.abspath(args.out)) or ".", exist_ok=True)

    if args.engine == "gemini":
        gemini_tts_generate(text, args.out, voice=args.voice or "Kore")
    else:
        edge_tts_generate(text, args.out, voice=args.voice or DEFAULT_VOICE, rate=args.rate, pitch=args.pitch)


if __name__ == "__main__":
    main()
