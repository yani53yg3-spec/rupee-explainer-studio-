---
name: editorial-explainer
description: Build editorial motion-graphics explainers from a script, narration, or footage using clean paper or tactical-grid backgrounds, framed footage, kinetic captions, and animated data. Use for vertical Shorts or horizontal explainer videos in this visual style.
---

# Editorial Explainer

## Start with the format

For each new video, ask **“Which format should the video use? 9:16 vertical (1080 × 1920) or 16:9 horizontal (1920 × 1080)?”** if the user has yet to specify it. Use an interactive choice when available or ask in chat. Wait for the answer before storyboarding or rendering. Keep the existing format when revising a video unless the user requests a change.

Work from the supplied script or narration and any supplied footage. Ask for source material only if the request leaves you without enough to begin. Use 60 fps by default and honor a request for 30 fps. Read [the production guide](references/production.md) before planning shots.

## Produce the video

1. Time the visual beats and captions to narration. Plan the opening image, persistent stage, data reveals, and transitions before building.
2. Use the project's renderer when it supports the chosen dimensions and visual controls. In an empty workspace, build a time-driven HTML/Canvas or Python renderer, then encode with FFmpeg. Check that the runtime can load fonts and decode supplied media before rendering the full timeline.
3. Compose the footage, stage graphics, and captions for the chosen format. Mix the narration, groove, and cue-timed Foley. Make the render deterministic so any frame can be previewed independently.
4. Export and inspect 4–5 representative PNGs, including the opening, a footage beat when footage is used, a data reveal, and the closing frame. Fix clipping, bad glyphs, awkward crops, and overlap with platform UI. Review the opening and ending together for loop continuity on Shorts.
5. Verify the encoded MP4 dimensions, frame rate, and audio track. Deliver the MP4 and opening still using the available preview or file links. If rendering is blocked, identify what was verified and the dependency needed to finish.
