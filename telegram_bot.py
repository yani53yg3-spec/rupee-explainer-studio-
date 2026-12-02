#!/usr/bin/env python3
"""
Rupee Explainer Studio — Interactive Telegram Bot Controller
============================================================

Run on your laptop (or Oracle Cloud VPS) to control the entire Shorts pipeline
from Telegram with strict human-in-the-loop approval at every stage:
  1. Send a topic or script -> Approve Script & Voice
  2. Listen to generated audio in Telegram -> Approve (or Speed Up locally)
  3. Watch rendered 1080x1920 MP4 in Telegram -> Approve Video
  4. Review YouTube Title/Description/Tags/Schedule + IG Caption -> Approve & Post!

Required in .env:
  TELEGRAM_BOT_TOKEN=<token from @BotFather>
  TELEGRAM_ALLOWED_USER_ID=<your numeric Telegram user ID (optional, recommended)>
  GEMINI_API_KEY=<your Gemini API key>
"""

import asyncio
import datetime
import json
import os
import re
import subprocess
import sys
import time

from google import genai
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_DIR = os.path.join(ROOT_DIR, "engine")
PROJECTS_DIR = os.path.join(ROOT_DIR, "projects")
PYTHON = sys.executable

# Per-chat state
SESSIONS: dict[int, dict] = {}


def load_env():
    for candidate in [os.path.join(ROOT_DIR, ".env"), os.path.join(ENGINE_DIR, ".env")]:
        if os.path.exists(candidate):
            with open(candidate, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    k, v = line.split("=", 1)
                    os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def is_authorized(user_id: int) -> bool:
    allowed = os.environ.get("TELEGRAM_ALLOWED_USER_ID", "").strip()
    if not allowed:
        return True
    return str(user_id) in [x.strip() for x in allowed.split(",")]


def gemini_client():
    return genai.Client(api_key=os.environ["GEMINI_API_KEY"])


def run_cmd_sync(cmd: list[str]) -> tuple[int, str]:
    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    res = subprocess.run(cmd, cwd=ROOT_DIR, env=env, capture_output=True)
    out = res.stdout.decode("utf-8", errors="replace") + "\n" + res.stderr.decode("utf-8", errors="replace")
    return res.returncode, out.strip()


def draft_script_from_topic(topic: str) -> str:
    client = gemini_client()
    prompt = (
        "Write a punchy, high-retention 35-second Hinglish YouTube Shorts script for @movingxmoney.\n"
        "Format as a fast 2-person dialogue using Host1: and Host2: prefixes.\n"
        "Include real Indian rupee numbers/unit economics, a strong 3-second hook, and end with a comment CTA.\n"
        f"Topic: {topic}\n\nOutput ONLY the script lines."
    )
    resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    return resp.text.strip()


def generate_storyboard_with_gemini(proj_dir: str, script_text: str):
    timeline_path = os.path.join(proj_dir, "timeline.json")
    with open(timeline_path, "r", encoding="utf-8") as f:
        tl = json.load(f)

    dur = tl.get("duration_sec", 30.0)
    segs_summary = "\n".join(
        f"[{s['start']:.2f} - {s['end']:.2f}] {s['text']}" for s in tl.get("segments", [])
    )

    client = gemini_client()
    prompt = f"""You are an expert motion-graphics developer for @movingxmoney YouTube Shorts (1080x1920 vertical).
Generate TWO JSON/HTML blocks for this {dur:.2f}s video:
1. `sfx_cues.json`: JSON array of {{"t": float, "type": "swipe"|"put"|"hold"|"pop"|"coin"|"counter"|"stamp"|"check_ding"|"breath_whoosh"}} synced to scene transitions.
2. `episode.html`: Complete standalone HTML5 file loading `<script src="../../engine/kit.js"></script>` with:
   - `window.EPISODE_DURATION = {dur:.2f};`
   - `window.renderAt = function(t) {{ ... }}` (pure deterministic function of `t`)
   - 1080x1920 vertical layout (`html, body, #stage {{ width: 1080px !important; height: 1920px !important; }}`)
   - Alternate between trendy full-color impact frames (Crimson `#DC2626`, Amber `#F59E0B`, Emerald `#16A34A`) and dark editorial cards (`#141820`), one focal number/point per beat (zero clutter).
   - Use `PK.liveCaptionHTML(...)` at `bottom: 510` for word-by-word Hinglish captions, `PK.donutChartSVG`, `PK.lineChartSVG`, and `PK.slideStyle`.

Script:
{script_text}

Audio Segments ({dur:.2f}s):
{segs_summary}

Return strictly in this format:
```json
[...sfx_cues...]
```
```html
<!DOCTYPE html>
...
```"""

    resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    txt = resp.text
    sfx_match = re.search(r"```json\s*(.*?)\s*```", txt, re.DOTALL)
    html_match = re.search(r"```html\s*(.*?)\s*```", txt, re.DOTALL)
    if not sfx_match or not html_match:
        raise RuntimeError("Gemini did not return valid ```json and ```html blocks.")

    with open(os.path.join(proj_dir, "sfx_cues.json"), "w", encoding="utf-8") as f:
        f.write(sfx_match.group(1).strip())
    with open(os.path.join(proj_dir, "episode.html"), "w", encoding="utf-8") as f:
        f.write(html_match.group(1).strip())


def draft_metadata_with_gemini(script_text: str) -> dict:
    client = gemini_client()
    tomorrow = (datetime.date.today() + datetime.timedelta(days=1)).isoformat()
    prompt = f"""Create YouTube Shorts + Instagram Reel metadata in JSON for @movingxmoney from this script.
Return ONLY valid JSON with keys: title, description, ig_caption, tags (array of strings), schedule (default "{tomorrow}T18:00:00+05:30").
Keep title under 90 chars with #Shorts.

Script:
{script_text}"""
    resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
    m = re.search(r"\{.*\}", resp.text, re.DOTALL)
    meta = json.loads(m.group(0)) if m else {}
    meta.setdefault("category", "27")
    meta.setdefault("privacy", "private")
    meta.setdefault("schedule", f"{tomorrow}T18:00:00+05:30")
    return meta


# ---------------------------------------------------------------------------
# Telegram Handlers
# ---------------------------------------------------------------------------
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update.effective_user.id):
        return
    await update.message.reply_text(
        "🎬 *Moving X Money Studio Bot Ready!*\n\n"
        f"Your Telegram User ID: `{update.effective_user.id}`\n\n"
        "Send any **topic** (e.g., *Why Zerodha makes crores with zero ads*) "
        "or paste a **full Hinglish script** to start!",
        parse_mode="Markdown",
    )


async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_authorized(update.effective_user.id):
        return

    chat_id = update.effective_chat.id
    text = update.message.text.strip()
    if not text:
        return

    slug = f"tg_{int(time.time())}"
    proj_dir = os.path.join(PROJECTS_DIR, slug)
    os.makedirs(proj_dir, exist_ok=True)

    is_full_script = len(text.split()) >= 20 or "Host1:" in text
    if not is_full_script:
        await update.message.reply_text("✍️ Drafting a 35s Hinglish Shorts script from your topic...")
        script_text = await asyncio.to_thread(draft_script_from_topic, text)
    else:
        script_text = text

    script_path = os.path.join(proj_dir, "script.txt")
    with open(script_path, "w", encoding="utf-8") as f:
        f.write(script_text)

    is_dual = "Host1:" in script_text and "Host2:" in script_text
    SESSIONS[chat_id] = {
        "proj_dir": proj_dir,
        "script_path": script_path,
        "script_text": script_text,
        "dual": is_dual,
    }

    kb = InlineKeyboardMarkup([
        [
            InlineKeyboardButton("✅ Approve (Dual Voice)", callback_data="gen_audio_dual"),
            InlineKeyboardButton("✅ Approve (Solo Puck)", callback_data="gen_audio_solo"),
        ],
        [InlineKeyboardButton("❌ Cancel", callback_data="cancel")],
    ])
    await update.message.reply_text(
        f"📋 *Stage 1: Review Script*\n\n{script_text}\n\nTap below to generate audio:",
        reply_markup=kb,
        parse_mode="Markdown",
    )


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    if not is_authorized(query.from_user.id):
        return

    chat_id = query.message.chat_id
    sess = SESSIONS.get(chat_id)
    if not sess:
        await query.edit_message_text("⚠️ Session expired. Send a new topic or script to start.")
        return

    action = query.data
    proj_dir = sess["proj_dir"]

    if action == "cancel":
        SESSIONS.pop(chat_id, None)
        await query.edit_message_text("❌ Cancelled.")
        return

    # STAGE 2: Generate Audio
    if action in ("gen_audio_dual", "gen_audio_solo"):
        await query.edit_message_text("🎙️ Generating Gemini TTS audio & aligning timestamps...")
        raw_wav = os.path.join(proj_dir, "raw_voice.wav")
        tts_cmd = [
            PYTHON, os.path.join(ENGINE_DIR, "tts.py"),
            "--script", sess["script_path"],
            "--out", raw_wav,
            "--engine", "gemini",
            "--speed", "1.15",
        ]
        if action == "gen_audio_dual":
            tts_cmd.extend(["--style", "conversational", "--speakers", "Host1=Puck,Host2=Kore"])
        else:
            tts_cmd.extend(["--style", "energetic", "--voice", "Puck"])

        rc1, out1 = await asyncio.to_thread(run_cmd_sync, tts_cmd)
        if rc1 != 0:
            await query.message.reply_text(f"❌ TTS failed:\n`{out1[-600:]}`", parse_mode="Markdown")
            return

        prep_cmd = [PYTHON, os.path.join(ROOT_DIR, "run.py"), "prepare", "--audio", raw_wav, "--project", proj_dir, "--raw-voice"]
        rc2, out2 = await asyncio.to_thread(run_cmd_sync, prep_cmd)
        if rc2 != 0:
            await query.message.reply_text(f"❌ Align failed:\n`{out2[-600:]}`", parse_mode="Markdown")
            return

        mp3_path = os.path.join(proj_dir, "clean_voice.mp3")
        kb = InlineKeyboardMarkup([
            [
                InlineKeyboardButton("✅ Approve Audio", callback_data="gen_video"),
                InlineKeyboardButton("⚡ Speed Up 1.1x (Free)", callback_data="speed_up_audio"),
            ],
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel")],
        ])
        await query.message.reply_audio(
            audio=open(mp3_path, "rb"),
            caption="🎧 *Stage 2: Listen & Approve Audio*",
            reply_markup=kb,
            parse_mode="Markdown",
        )
        return

    # Optional free local speed-up
    if action == "speed_up_audio":
        await query.edit_message_caption("⚡ Speeding up locally (0 API cost) & re-aligning...")
        raw_wav = os.path.join(proj_dir, "raw_voice.wav")
        tmp_wav = os.path.join(proj_dir, "raw_fast.wav")
        await asyncio.to_thread(run_cmd_sync, ["ffmpeg", "-y", "-i", raw_wav, "-af", "atempo=1.10", tmp_wav])
        os.replace(tmp_wav, raw_wav)
        await asyncio.to_thread(
            run_cmd_sync,
            [PYTHON, os.path.join(ROOT_DIR, "run.py"), "prepare", "--audio", raw_wav, "--project", proj_dir, "--raw-voice"],
        )
        mp3_path = os.path.join(proj_dir, "clean_voice.mp3")
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Approve Audio", callback_data="gen_video")],
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel")],
        ])
        await query.message.reply_audio(
            audio=open(mp3_path, "rb"),
            caption="🎧 *Updated Faster Audio — Approve to Render Video*",
            reply_markup=kb,
            parse_mode="Markdown",
        )
        return

    # STAGE 3: Build Storyboard & Render 1080x1920 Video
    if action == "gen_video":
        await query.edit_message_caption("🎨 Building 4-mode storyboard & rendering 1080×1920 Short (~60–90s)...")
        try:
            await asyncio.to_thread(generate_storyboard_with_gemini, proj_dir, sess["script_text"])
        except Exception as exc:
            await query.message.reply_text(f"❌ Storyboard error: {exc}")
            return

        rc, out = await asyncio.to_thread(
            run_cmd_sync,
            [PYTHON, os.path.join(ROOT_DIR, "run.py"), "render", "--project", proj_dir, "--short", "--crf", "19"],
        )
        if rc != 0:
            await query.message.reply_text(f"❌ Render failed:\n`{out[-600:]}`", parse_mode="Markdown")
            return

        mp4_path = os.path.join(proj_dir, "final_video.mp4")
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("✅ Approve Video & Draft Metadata", callback_data="draft_meta")],
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel")],
        ])
        await query.message.reply_video(
            video=open(mp4_path, "rb"),
            caption="🎬 *Stage 3: Watch & Approve Video*",
            reply_markup=kb,
            parse_mode="Markdown",
        )
        return

    # STAGE 4: Draft Metadata for Approval
    if action == "draft_meta":
        await query.edit_message_caption("📝 Drafting YouTube & Instagram metadata...")
        meta = await asyncio.to_thread(draft_metadata_with_gemini, sess["script_text"])
        meta_path = os.path.join(proj_dir, "metadata.json")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton("🚀 Approve & Post Both", callback_data="post_both")],
            [
                InlineKeyboardButton("📺 YouTube Only", callback_data="post_youtube"),
                InlineKeyboardButton("📸 Instagram Only", callback_data="post_instagram"),
            ],
            [InlineKeyboardButton("❌ Cancel", callback_data="cancel")],
        ])
        msg = (
            "📋 *Stage 4: Approve Upload Metadata*\n\n"
            f"*YouTube Title:*\n`{meta.get('title', '')}`\n\n"
            f"*Schedule:* `{meta.get('schedule', '')}`\n\n"
            f"*Tags:* `{', '.join(meta.get('tags', []))}`\n\n"
            f"*IG Caption:*\n{meta.get('ig_caption', '')[:400]}..."
        )
        await query.message.reply_text(msg, reply_markup=kb, parse_mode="Markdown")
        return

    # STAGE 5: Upload / Schedule
    if action in ("post_both", "post_youtube", "post_instagram"):
        platform = action.replace("post_", "")
        await query.edit_message_text(f"🚀 Uploading to *{platform.upper()}*...", parse_mode="Markdown")
        rc, out = await asyncio.to_thread(
            run_cmd_sync,
            [PYTHON, os.path.join(ROOT_DIR, "run.py"), "upload", "--project", proj_dir, "--platform", platform],
        )
        if rc != 0:
            await query.message.reply_text(f"⚠️ Upload finished with error:\n`{out[-800:]}`", parse_mode="Markdown")
        else:
            await query.message.reply_text(f"✅ *Published / Scheduled ({platform})!*\n\n`{out[-700:]}`", parse_mode="Markdown")


def main():
    load_env()
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit(
            "ERROR: TELEGRAM_BOT_TOKEN missing in .env!\n"
            "Create a bot via @BotFather on Telegram and add TELEGRAM_BOT_TOKEN=... to .env"
        )
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))
    app.add_handler(CallbackQueryHandler(handle_callback))
    print("Telegram Bot is running... Press Ctrl+C to stop.", flush=True)
    app.run_polling()


if __name__ == "__main__":
    main()
