---
name: rupee-explainer
description: >-
  End-to-end generator for @PaisaDecodeHQ-style Hinglish finance and business unit-economics
  explainer videos. Upload an audio file or provide a script, and this skill guides you through
  creating a polished 1920x1080 animated video with procedural music, finance SFX, and
  signature visual systems. Activate when the user asks to create an explainer video,
  unit-economics breakdown, rupee profit explainer, or animated finance video.
---

# Rupee Explainer Studio — Agent Skill

Turns a raw voiceover (`.aac`, `.mp3`, `.m4a`, `.wav`) or text script into a polished `1920×1080` animated Hinglish finance explainer video using the deterministic HTML5/SVG/CSS → Headless Chromium → FFmpeg engine.

> **Repo Root:** Find the `rupee-explainer-studio` directory in the workspace. All paths below are relative to that root.

## Core Visual Identity Rules

1. **Alternate All 3 Signature Scene Systems (Never Stay on One Static Layout):**
   - **Pastel Bokeh + 3D-Shaded SVG Pill Cast** (`PK.pastelBokehStage` + `PK.pillCharacterSVG` + `PK.expenseMonsterSVG`): Use for hooks, owner/family dialogues ("CHAI PE"), and red horned Expense Monsters (`RENT`, `SALARY`, `BIJLI`, `APP CUT`) chomping gold `₹` coins.
   - **Warm Tactile Dot-Grid Paper** (`PK.dotGridPaperStage` + `PK.sourceCardHTML`): Use for real owner P&L numbers, unit-economics tables, 7-day slot grids, and tilted orange **`REAL`** / **`TRAP`** rubber-stamp reveals.
   - **Dark Tactical Financial HUD** (`PK.darkNeonHUDStage` + `PK.telemetryHUDHTML` + `PK.isoBoxSVG`): Use for live `JEB MEIN: ₹...` wallet deductions, `[✓]` interactive checklists, break-even bars, and top-down **3D Isometric Dioramas** (shops, petrol pumps, kitchens, gaming cafés, roads with 3D cars).
   - **Radial Gradient Breath Resets** (`PK.radialBreathCard`): Insert a `1.8s–2.5s` full-bleed Emerald (`emerald`) or Royal Indigo (`indigo`) kinetic title/counter card every `45–75s` to reset viewer retention between dense math blocks.

2. **Zero Noisy Subtitle Clutter:** Use crisp floating white pill badges (`PK.pillBadgeHTML("CHAI PE", { dot: "#FACC15" })`), live Indian-formatted rupee counters (`PK.formatINR(140000)` → `₹1,40,000`), and `2.5s–5s` additive visual beats instead of bottom subtitle walls.

3. **80 / 20 Creative Rule:** Use `kit.js` for the 80% core rig (characters, monsters, bokeh, dot-grid, HUD, source cards, isometric projection) and **write bespoke SVG props/dioramas (20%)** tailored to the episode's exact business topic (e.g., biryani pot, fuel dispenser, PS5 station, coaching classroom).

## Component API Quick Reference

| Function | Purpose |
|---|---|
| `PK.pastelBokehStage(t, {bg, orbs})` | Soft pastel background with floating bokeh orbs |
| `PK.dotGridPaperStage(t)` | Warm tactile micro-dot grid paper background |
| `PK.darkNeonHUDStage(t, {accent, glow})` | Dark tactical financial HUD background |
| `PK.pillCharacterSVG(id, t, opts)` | 3D-shaded glossy pill character with moods, outfits, props |
| `PK.expenseMonsterSVG(id, t, opts)` | Red horned expense monster chomping gold coins |
| `PK.sourceCardHTML(opts)` | Dot-grid evidence card with rows and rubber stamp |
| `PK.telemetryHUDHTML(opts)` | Live checklist + wallet counter + progress bar |
| `PK.radialBreathCard(t, lt, opts)` | Emerald/Indigo kinetic breath reset card |
| `PK.isoBoxSVG(x,y,z, w,d,h, colors, ox,oy,tile)` | 3D isometric box primitive for dioramas |
| `PK.blueprintThumbnailHTML(opts)` | YouTube Blueprint Thumbnail generator |
| `PK.pillBadgeHTML(text, {dot, x, y, u})` | Floating pill badge label |
| `PK.formatINR(n)` | Format number as `₹1,40,000` |
| `PK.formatIndianNumber(n)` | Format number as `1,40,000` (no ₹) |
| `PK.prog(t, start, dur)` | Progress utility: 0→1 over [start, start+dur] |
| `PK.outCubic(u)`, `PK.inOutCubic(u)`, `PK.spring(u)` | Easing functions |
| `PK.lerp(a, b, u)` | Linear interpolation |

### PK.pillCharacterSVG Options
- `x, y` — center position
- `scale` — size multiplier (default 1.0)
- `outfit` — `"casual_teal"`, `"office_tie"`, `"casual_orange"`, `"casual_indigo"`, `"sari_mummy"`, `"gamer_hoodie"`, `"kurta_saffron"`, `"chef_white"`
- `hair` — `"classic"`, `"bun_bindi"`
- `glasses` — boolean
- `headphones` — boolean
- `mood` — `"talking"`, `"happy"`, `"shocked"`, `"skeptical"`, `"worried"`, `"angry"`, `"sad"`
- `speaking` — boolean (animates mouth)
- `look` — `"front"`, `"left"`, `"right"`, `"up"`
- `prop` — `"chai"`, `"coin"`, `"phone"`, `"laptop"`, `"none"`
- `propSide` — `"left"`, `"right"`
- `enterU` — 0→1 entrance animation progress
- `phase` — float, offsets idle breathing animation

### PK.radialBreathCard Themes
- `theme` — `"emerald"`, `"indigo"`, `"midnight"`, `"orange"`

### PK.blueprintThumbnailHTML Options
- `headline` — bold banner headline (e.g. `"SO YOU WANT TO OPEN A CLOUD KITCHEN?"`)
- `centerSVG` — SVG markup centered in canvas
- `callouts` — optional array of 4 `{ x, y, text, sub, color, ax1, ay1, ax2, ay2 }` curved arrow callouts

### PK.expenseMonsterSVG Options
- `x, y` — center position
- `label` — text label (e.g., `"RENT"`, `"APP 32%"`)
- `colorTop/Mid/Bot` — gradient colors (default red)
- `enterU` — 0→1 entrance
- `phase` — idle animation offset

### SFX Cue Types for sfx_cues.json
```json
[
  { "t": 0.12, "type": "pop", "pan": -0.4 },
  { "t": 0.75, "type": "coin", "pan": 0.0 },
  { "t": 1.15, "type": "chomp", "pan": -0.35 },
  { "t": 2.00, "type": "counter", "dur": 1.0, "pan": 0.0 },
  { "t": 4.50, "type": "stamp", "pan": 0.25 },
  { "t": 6.00, "type": "check_ding", "pan": 0.3 },
  { "t": 8.00, "type": "breath_whoosh" }
]
```

## Step-by-Step Workflow

### Step 1: Clean, Master & Align Uploaded Audio
Run the audio pipeline in `prepare` mode:
```powershell
python run.py prepare --audio "<uploaded_audio_path>" --project "<project_dir>"
```
Or if starting from a script:
```powershell
python run.py prepare --script "<script.txt>" --project "<project_dir>"
```
This outputs:
- `<project_dir>/clean_voice.wav` & `clean_voice.mp3` (dual RNNoise denoised, excited presenter prosody, -16 LUFS)
- `<project_dir>/timeline.json` (exact `duration_sec` and word/phrase timestamps)

Always listen to a slice of `clean_voice.mp3` to verify quality.

### Step 2: Author Episode Storyboard (`episode.html`) & Foley Cues (`sfx_cues.json`)
Create `<project_dir>/episode.html` loading `../../engine/kit.js` (adjust relative path based on project location) and exposing:
- `window.EPISODE_DURATION = <timeline.duration_sec>;`
- `window.EPISODE_PREVIEW_TIMES = [ ... ];` (one timestamp per major scene)
- `window.renderAt = function(t) { ... }` — **100% deterministic function of `t` in seconds** — never use `setTimeout` or `requestAnimationFrame`!
- `window.renderThumbnail = function() { ... }` using `PK.blueprintThumbnailHTML(...)` ("SO YOU WANT TO OPEN A [BUSINESS]?" + central vector/isometric hero + 4 curved black pain-point arrows).

**Reference implementation:** `examples/cloud-kitchen/episode.html`

Write `<project_dir>/sfx_cues.json` syncing tactile cues (`pop`, `coin`, `chomp`, `counter`, `stamp`, `check_ding`, `breath_whoosh`) to exact visual beat timestamps.

### Step 3: Fast Lossless Preview & Visual QA (Mandatory Before Full Render)
```powershell
python run.py preview --project "<project_dir>"
```
Inspect `thumbnail.png` and PNGs in `previews/` to verify zero text overlap, crisp Indian Rupee formatting, and balanced margins. Fix any layout issue before full rendering.

### Step 4: Mix Finance Foley & Render Final 1080p MP4
```powershell
python run.py render --project "<project_dir>"
```
This automatically:
1. Generates preview PNGs + thumbnail
2. Mixes voiceover + ducked documentary groove + finance SFX → `mixed_audio.wav`
3. Renders parallel Chromium frames into FFmpeg H.264 (crf 17) → `final_video.mp4`

Verify output with `ffprobe` and present clickable `file:///` links to both `final_video.mp4` and `thumbnail.png`.

### Critical Rules
- **`renderAt(t)` must be pure** — same `t` → same visual. Zero randomness, zero side effects.
- **Alternate scene systems** — never use the same background type for 2 consecutive scenes.
- **Insert breath resets** every 45–75 seconds for long episodes.
- **Indian formatting** — always use `PK.formatINR()` for rupee amounts, `PK.formatIndianNumber()` for plain numbers.
- **kit.js path in episode.html** — from `projects/<name>/episode.html`, use `../../engine/kit.js`. From `examples/<name>/episode.html`, same `../../engine/kit.js`.
