# Architecture

## Data Flow

```
Input (Audio OR Script)
         │
         ▼
┌─────────────────────┐
│  engine/tts.py      │  (only if --script provided)
│  Edge TTS / Gemini  │  Script → raw_voice.wav
└────────┬────────────┘
         │
         ▼
┌─────────────────────┐
│  engine/             │
│  audio_pipeline.py   │  --mode prepare
│  (RNNoise + Whisper) │  raw audio → clean_voice.wav + timeline.json
└────────┬────────────┘
         │
         ▼
┌─────────────────────────────────────────────────┐
│  AI Agent (Antigravity / Claude Code / Codex)    │
│  Reads skill SKILL.md + timeline.json            │
│  Writes episode.html + sfx_cues.json             │
│  Uses engine/kit.js (PK component library)       │
└────────┬────────────────────────────────────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐  ┌──────────────────┐
│ Preview │  │ audio_pipeline.py │
│ PNGs   │  │ --mode mix        │
│ + Thumb│  │ voice + groove +  │
│        │  │ SFX → mixed.wav   │
└────────┘  └────────┬─────────┘
                     │
                     ▼
           ┌──────────────────┐
           │ render_engine.mjs │
           │ Parallel Chromium │
           │ → FFmpeg H.264   │
           │ → final_video.mp4│
           └──────────────────┘
```

## File Formats

### timeline.json
```json
{
  "duration_sec": 274.8,
  "language": "hi",
  "segments": [
    {
      "start": 0.0,
      "end": 3.2,
      "text": "Aaj hum dekhenge...",
      "words": [
        { "start": 0.0, "end": 0.4, "word": "Aaj" },
        { "start": 0.4, "end": 0.7, "word": "hum" }
      ]
    }
  ]
}
```

### episode.html
Must expose:
- `window.EPISODE_DURATION` — total duration in seconds
- `window.EPISODE_PREVIEW_TIMES` — array of preview timestamps
- `window.renderAt(t)` — deterministic render function
- `window.renderThumbnail()` — thumbnail render function
- Loads `engine/kit.js` via relative `<script>` tag

### sfx_cues.json
Array of sound effect cues:
```json
[
  { "t": 0.12, "type": "pop", "pan": -0.4 },
  { "t": 0.75, "type": "coin", "pan": 0.0, "gain": 1.0 },
  { "t": 2.00, "type": "counter", "dur": 1.0, "pan": 0.0 },
  { "t": 4.50, "type": "stamp", "pan": 0.25 }
]
```

**Available SFX types:**
| Type | Sound | Use For |
|------|-------|---------|
| `pop` | UI bubble pop | Card/badge appearances |
| `coin` | Metallic coin ring | Rupee reveals, money animations |
| `chomp` | Crunchy chomp | Expense monster eating coins |
| `counter` | Rapid ascending ticks | Number counters spinning up |
| `stamp` | Heavy rubber stamp slam | "REAL" / "TRAP" stamp reveals |
| `check_ding` | Two-tone chime | Checklist items completing |
| `breath_whoosh` | Soft breath swoosh | Scene transitions, breath resets |

## Engine Components

### kit.js (PK Library)
~684 lines of pure SVG + HTML5 + CSS component generators. All functions are deterministic — same inputs always produce the same visual output.

**3 Scene Systems:**
1. **Pastel Bokeh** — Soft gradient backgrounds with floating luminous orbs
2. **Dot-Grid Paper** — Warm tactile paper with micro-dot grid pattern
3. **Dark Neon HUD** — Financial dashboard with neon accents

### audio_pipeline.py
- `--mode prepare`: Neural denoising (RNNoise) → dead-air tightening → excited presenter prosody → Whisper alignment
- `--mode mix`: Procedural 108 BPM bass groove + Foley SFX synthesis + vocal-pocket ducking

### render_engine.mjs
- Parallel headless Chromium workers (Playwright) → FFmpeg H.264 pipeline
- Supports `--previews auto`, `--thumb`, `--fps`, `--workers`, `--crf`
- Uses system Chrome/Edge (no Puppeteer bundled browser)

### tts.py
- Edge TTS (free, no API key) with Hindi/English voices
- Optional Gemini TTS with API key
