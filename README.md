# 💰 Rupee Explainer Studio

> Generate **@PaisaDecodeHQ-style** animated Hinglish finance & business explainer videos from just an **audio file** or **text script**.

Upload your voiceover → AI agent writes the visual storyboard → engine renders a polished **1920×1080 MP4** with procedural music, finance SFX, 3D pill characters, expense monsters, isometric dioramas, and signature PaisaDecode visual systems.

---

## ✨ What You Get

| Input | Output |
|-------|--------|
| Raw voice recording (`.mp3`, `.aac`, `.wav`, `.m4a`) | Cleaned & mastered voiceover, timeline, 1080p animated MP4 |
| Text script (`.txt`) | Auto-generated voiceover (Edge TTS) + everything above |

**Visual Systems (auto-alternating):**
- 🎀 **Pastel Bokeh** — Soft gradient backgrounds + 3D pill characters + expense monsters
- 📄 **Dot-Grid Paper** — Warm tactile paper + P&L source cards + rubber stamp reveals
- 🖥️ **Dark Neon HUD** — Tactical dashboard + live wallets + 3D isometric dioramas
- 🌊 **Breath Resets** — Kinetic emerald/indigo/orange counter cards

---

## 🚀 Quick Start

### Prerequisites
- **Python 3.10+** with pip
- **Node.js 18+** with npm
- **FFmpeg** (must be on PATH)
- **Chrome or Edge** browser installed
- An **AI coding agent** (Antigravity, Claude Code, Codex CLI, Cursor, etc.)

### Install

```bash
git clone https://github.com/yani53yg3-spec/rupee-explainer-studio-.git
cd rupee-explainer-studio-
pip install -r requirements.txt
npm install
python run.py doctor
```

### Usage (3 steps)

**Step 1: Prepare your audio**
```bash
# From an audio file:
python run.py prepare --audio my_voice.mp3 --project ./projects/my_episode

# Or from a script:
python run.py prepare --script my_script.txt --project ./projects/my_episode
```

**Step 2: Have your AI agent write the storyboard**

Tell your AI agent:
> "Read the rupee-explainer skill and create an episode.html storyboard for the audio in `./projects/my_episode/`"

The agent reads `timeline.json`, writes `episode.html` + `sfx_cues.json` using the PK component library.

**Step 3: Render the final video**
```bash
python run.py render --project ./projects/my_episode
```

Output: `projects/my_episode/final_video.mp4` + `thumbnail.png` 🎉

---

## Install the Editorial Explainer Codex skill

In Codex, enter this prompt:

> Use $skill-installer to install the skill at https://github.com/yani53yg3-spec/rupee-explainer-studio-/tree/main/skills/editorial-explainer

Restart Codex, attach your script or voiceover (plus any footage), then enter:

> Use $editorial-explainer to turn my voiceover into an editorial video.

The skill asks you to choose **9:16 vertical (1080 × 1920)** or **16:9 horizontal (1920 × 1080)** before storyboarding if you haven't specified a format. It guides Codex through the paper and tactical-grid layouts, archival footage framing, kinetic captions, animated data, and MP4 export. Full rendering requires FFmpeg and a compatible local renderer.

## 🏗️ Architecture

```
Input (Audio / Script)
       │
       ▼
   TTS Engine ──────────── (only if script provided)
       │
       ▼
   Audio Pipeline ──────── RNNoise denoise → prosody → Whisper alignment
       │
       ▼
   AI Agent ────────────── Reads skill → writes episode.html + sfx_cues.json
       │
       ▼
   Preview QA ──────────── PNG previews + Blueprint thumbnail
       │
       ▼
   Audio Mix ───────────── Voice + 108 BPM groove + finance SFX
       │
       ▼
   Render Engine ───────── Parallel Chromium → FFmpeg H.264 → 1080p MP4
```

## 📂 Project Structure

```
rupee-explainer-studio/
├── run.py                          # Main CLI entry point
├── engine/
│   ├── kit.js                      # PK visual component library (684 lines)
│   ├── audio_pipeline.py           # Audio cleaning + SFX mixing
│   ├── render_engine.mjs           # Parallel Chromium → FFmpeg renderer
│   └── tts.py                      # Text-to-speech (Edge TTS / Gemini)
├── .agents/skills/rupee-explainer/
│   └── SKILL.md                    # Antigravity agent skill
├── .claude/skills/rupee-explainer/
│   └── SKILL.md                    # Claude Code agent skill
├── AGENTS.md                       # Quick reference for any AI agent
├── docs/
│   ├── ARCHITECTURE.md             # Technical deep dive
│   └── SCENE_TEMPLATES.md          # Copy-paste scene templates
├── examples/
│   └── cloud-kitchen/              # Working demo episode
│       ├── episode.html
│       ├── sfx_cues.json
│       ├── thumbnail.png
│       └── previews/
├── projects/                       # Your episodes go here
├── requirements.txt                # Python dependencies
├── package.json                    # Node dependencies
└── LICENSE                         # MIT
```

## 🤖 Supported AI Agents

| Agent | Skill Location | Auto-Discovery |
|-------|---------------|----------------|
| **Antigravity** | `.agents/skills/rupee-explainer/SKILL.md` | ✅ Automatic |
| **Claude Code** | `.claude/skills/rupee-explainer/SKILL.md` | ✅ Automatic |
| **Codex CLI** | `AGENTS.md` | ✅ Reads AGENTS.md |
| **Cursor / Others** | `AGENTS.md` | Manual — point to AGENTS.md |

## 🎨 Visual Component Library (kit.js)

The `PK` library provides all visual building blocks:

| Component | Function |
|-----------|----------|
| Pastel bokeh backgrounds | `PK.pastelBokehStage(t, opts)` |
| Dot-grid paper | `PK.dotGridPaperStage(t)` |
| Dark neon HUD | `PK.darkNeonHUDStage(t, opts)` |
| 3D pill characters | `PK.pillCharacterSVG(id, t, opts)` |
| Expense monsters | `PK.expenseMonsterSVG(id, t, opts)` |
| Source cards + stamps | `PK.sourceCardHTML(opts)` |
| Telemetry HUD | `PK.telemetryHUDHTML(opts)` |
| Breath reset cards | `PK.radialBreathCard(t, lt, opts)` |
| 3D isometric boxes | `PK.isoBoxSVG(...)` |
| Blueprint thumbnails | `PK.blueprintThumbnailHTML(opts)` |
| Pill badges | `PK.pillBadgeHTML(text, opts)` |
| Indian rupee format | `PK.formatINR(140000)` → `₹1,40,000` |

## 🎵 Audio Features

- **Neural denoising** — Dual RNNoise pass for studio-clean audio
- **Excited presenter prosody** — Dynamic pitch + energy enhancement
- **Whisper alignment** — Word-level timestamps for precise scene sync
- **Procedural groove** — 108 BPM plucked bass + soft shaker
- **Finance SFX** — pop, coin, chomp, counter, stamp, check_ding, breath_whoosh
- **Vocal-pocket ducking** — Music automatically ducks under speech

## 🎤 TTS Options

| Engine | API Key | Quality | Voices |
|--------|---------|---------|--------|
| **Edge TTS** (default) | None needed | Good | `hi-IN-MadhurNeural`, `hi-IN-SwaraNeural`, `en-IN-PrabhatNeural` |
| **Gemini TTS** | `GEMINI_API_KEY` | Excellent | `Kore`, `Puck`, `Charon`, etc. |

## 📋 CLI Reference

```bash
# Full pipeline (prepare + wait + render)
python run.py --audio voice.mp3 --project ./projects/ep1

# Prepare audio only
python run.py prepare --audio voice.mp3 --project ./projects/ep1
python run.py prepare --script script.txt --project ./projects/ep1

# Preview QA (after writing episode.html)
python run.py preview --project ./projects/ep1

# Mix audio + render final video
python run.py render --project ./projects/ep1 --fps 30 --crf 17

# Custom TTS voice
python run.py prepare --script script.txt --project ./projects/ep1 --voice hi-IN-SwaraNeural

# Using Gemini TTS
python run.py prepare --script script.txt --project ./projects/ep1 --tts-engine gemini
```

## 🗒️ Example: Cloud Kitchen Episode

The `examples/cloud-kitchen/` directory contains a complete working example:
- **Topic:** "₹250 Cloud Kitchen Biryani — Where Does Your Money Go?"
- **Duration:** 15 seconds (demo)
- **Scenes:** Expense monsters → Chai Pe dialogue → Breath reset → P&L card → Dark HUD diorama

Run it:
```bash
python run.py render --project ./examples/cloud-kitchen
```

## 📄 License

MIT — see [LICENSE](LICENSE)

---

**Made for Indian creators telling real business stories.** 🇮🇳
