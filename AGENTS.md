# Rupee Explainer Studio — Agent Instructions

This repository generates @PaisaDecodeHQ-style animated Hinglish finance explainer videos.

## For AI Coding Agents

If you are an AI coding agent (Codex CLI, Cursor, Copilot, etc.), read the full skill instructions:

- **Antigravity:** `.agents/skills/rupee-explainer/SKILL.md`
- **Claude Code:** `.claude/skills/rupee-explainer/SKILL.md`
- **Any other agent:** Read either of the above — they contain the same workflow.

## Quick Reference

1. `python run.py prepare --audio voice.mp3 --project ./projects/my_ep` — Clean & align audio
2. Write `episode.html` + `sfx_cues.json` using the PK component library (see skill docs)
3. `python run.py preview --project ./projects/my_ep` — Visual QA
4. `python run.py render --project ./projects/my_ep` — Final 1080p MP4

## Key Rules for episode.html
- Load `../../engine/kit.js` via `<script>` tag
- `window.renderAt(t)` must be a **pure deterministic function** of time `t`
- Alternate between 3 scene systems (Pastel Bokeh, Dot-Grid Paper, Dark HUD)
- Use `PK.formatINR()` for all rupee amounts
- Insert breath reset cards (`PK.radialBreathCard`) every 45-75 seconds
