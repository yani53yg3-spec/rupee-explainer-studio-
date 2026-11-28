---
name: rupee-explainer
description: >-
  End-to-end generator for @PaisaDecodeHQ-style Hinglish finance and business unit-economics
  explainer videos. Upload an audio file or provide a script, and this skill guides you through
  creating a polished 1920x1080 animated video with procedural music, finance SFX, and
  signature visual systems. Activate when the user asks to create an explainer video,
  unit-economics breakdown, rupee profit explainer, or animated finance video.
---

# Rupee Explainer Studio — Claude Code Skill

Turns a raw voiceover (`.aac`, `.mp3`, `.m4a`, `.wav`) or text script into a polished `1920×1080` animated Hinglish finance explainer video using the deterministic HTML5/SVG/CSS → Headless Chromium → FFmpeg engine.

> **Repo Root:** Find the `rupee-explainer-studio` directory in the workspace. All paths below are relative to that root.

## Core Visual Identity Rules

1. **Alternate All 3 Signature Scene Systems (Never Stay on One Static Layout):**
   - **Pastel Bokeh + 3D-Shaded SVG Pill Cast** (`PK.pastelBokehStage` + `PK.pillCharacterSVG` + `PK.expenseMonsterSVG`): hooks, dialogues, expense monsters chomping `₹` coins.
   - **Warm Tactile Dot-Grid Paper** (`PK.dotGridPaperStage` + `PK.sourceCardHTML`): P&L numbers, unit-economics tables, rubber-stamp reveals.
   - **Dark Tactical Financial HUD** (`PK.darkNeonHUDStage` + `PK.telemetryHUDHTML` + `PK.isoBoxSVG`): wallet deductions, checklists, break-even bars, 3D isometric dioramas.
   - **Radial Gradient Breath Resets** (`PK.radialBreathCard`): `1.8s–2.5s` kinetic title/counter card every `45–75s`.

2. **Zero Noisy Subtitle Clutter:** Use pill badges, live rupee counters, `2.5s–5s` visual beats.

3. **80 / 20 Creative Rule:** 80% from `kit.js` components, 20% bespoke SVG props per episode topic.

## Workflow

### Step 1: Prepare Audio
```bash
python run.py prepare --audio "<audio_path>" --project "<project_dir>"
# Or from script: python run.py prepare --script "<script.txt>" --project "<project_dir>"
```
Outputs `clean_voice.wav`, `clean_voice.mp3`, `timeline.json`.

### Step 2: Write Storyboard
Create `<project_dir>/episode.html` loading `../../engine/kit.js`:
- `window.EPISODE_DURATION = <duration>;`
- `window.EPISODE_PREVIEW_TIMES = [...];`
- `window.renderAt = function(t) { ... }` — MUST be pure function of `t`
- `window.renderThumbnail = function() { ... }`

Write `<project_dir>/sfx_cues.json` with cue types: `pop`, `coin`, `chomp`, `counter`, `stamp`, `check_ding`, `breath_whoosh`.

Reference: `examples/cloud-kitchen/episode.html`

### Step 3: Preview QA
```bash
python run.py preview --project "<project_dir>"
```

### Step 4: Render Final Video
```bash
python run.py render --project "<project_dir>"
```

## Component Quick Reference

| Function | Purpose |
|---|---|
| `PK.pastelBokehStage(t, opts)` | Pastel bokeh background |
| `PK.dotGridPaperStage(t)` | Dot-grid paper background |
| `PK.darkNeonHUDStage(t, opts)` | Dark tactical HUD background |
| `PK.pillCharacterSVG(id, t, opts)` | 3D pill character |
| `PK.expenseMonsterSVG(id, t, opts)` | Expense monster |
| `PK.sourceCardHTML(opts)` | Evidence card with stamp |
| `PK.telemetryHUDHTML(opts)` | Checklist + wallet HUD |
| `PK.radialBreathCard(t, lt, opts)` | Breath reset card |
| `PK.isoBoxSVG(...)` | 3D isometric box |
| `PK.blueprintThumbnailHTML(opts)` | YouTube thumbnail |
| `PK.pillBadgeHTML(text, opts)` | Floating pill badge |
| `PK.formatINR(n)` | `₹1,40,000` format |

### Character & Kit Options
- `outfit`: `casual_teal`, `office_tie`, `casual_orange`, `casual_indigo`, `sari_mummy`, `gamer_hoodie`, `kurta_saffron`, `chef_white`
- `mood`: `talking`, `happy`, `shocked`, `skeptical`, `worried`, `angry`, `sad`
- `prop`: `chai`, `coin`, `phone`, `laptop`, `none` (`propSide`: `left`, `right`)
- `look`: `front`, `left`, `right`, `up`
- `hair`: `classic`, `bun_bindi`
- `glasses`: boolean, `headphones`: boolean, `speaking`: boolean
- `enterU`: 0→1 entrance, `phase`: idle offset
- `radialBreathCard` `theme`: `emerald`, `indigo`, `midnight`, `orange`
- `blueprintThumbnailHTML`: `{ headline, centerSVG, callouts }`
- `telemetryHUDHTML`: `{ brand, chapter, checklist, walletLabel, walletValue, ... }` (set `brand: ""` to hide top-left watermark)
