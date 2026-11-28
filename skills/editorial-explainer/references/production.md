# Production guide

## Canvas and framing

- Use archival cream `#F3EDE0` with faint notebook rules or graph lines at about 6% opacity. For defense, space, and technology, use obsidian navy `#0B111A` with a subtle tactical grid. Keep the background clean of grain, dust, binder holes, fold creases, and heavy vignettes.
- Use two accents throughout the video. Start with crimson `#D62828` and cobalt `#1D4ED8`, or pair crimson with gold `#D99B26`. Use charcoal ink `#14181F` on cream and light neutral type on navy.
- Build the first 0.6 seconds around one strong focal visual that can serve as the thumbnail. Use a duotone split or a white archival frame over a halftone map or globe where the footage supports it. For Shorts and other looped videos, return to the opening composition over the final 0.8 seconds.
- On 9:16, reserve the right and bottom areas for platform UI and place kinetic captions around y=1240–1360 on the 1920px canvas. On 16:9, recompose the scene using the extra width for footage and comparisons. Keep captions inside a lower safe band and clear of the focal data. Lay out each format at its native dimensions.

## Real footage and stills

- Use an archival Polaroid card with a crisp 4:5 media crop, white border, and soft shadow. A 640 × 800 crop fits the vertical composition. Position it above the caption area in portrait or beside the supporting graphic in landscape. Use a small tracked monospace credit with verified subject, date, and source. Add a two- or three-word accent-outlined pill when it adds information.
- For a duotone comparison, place two clips in vertical crops, tint them with the chosen accents, and use a faint white grid. Align the frame boundaries with the comparison marks so the footage can morph into data bars.
- Keep supplied archival media inside these branded compositions. Preserve the focal subject in each crop and omit unverified credit details.

## Stage and motion

- Hold one anchor graphic per section, typically for 12–20 seconds when narration allows. Use a halftone globe, map silhouette, tile field, or semicircular chart. Animate values and comparisons directly on the stage.
- Show 2–4 spoken words per caption beat in bold condensed type. Color one key word and synchronize changes with speech. Place type directly on the canvas with enough contrast to read it.
- Match the motion to the information. Use arcs for trajectories, a seesaw or falling tiles for balance, a 10 × 5 or 10 × 10 isotype grid for counts, and diverging bars for comparisons. Use flat-ink dial or timeline ticks and a spring-eased needle for milestones.
- Draw short crimson marker circles and strike-throughs over the relevant area. Use thin leader lines with dot anchors and 2–4-word callouts. Reserve a rotated micro-stamp for a single major reveal if the story benefits from it.
- Keep the camera drift subtle, approximately 1.000× to 1.028×. Use spring entries and short 0.14–0.18 second transitions where neighboring scenes share elements. Give numbers and captions enough time to read.

## Audio and output

- Keep narration at unity gain where headroom permits. Start the editorial bass and percussion bed around −22 to −24 dB and duck it under speech.
- Cue brief paper slides to archival card entries, short 1.6 kHz ticks around 55 ms apart to counter fills, brush or paper accents to marker gestures, and a roughly 0.12-second 95-to-38 Hz thump to key reveals. Check the summed mix for clipping.
- Render vectors and type at 2× resolution and downsample to the selected output size. Encode using FFmpeg H.264 High, medium preset, CRF 17, yuv420p, AAC at 192 kbps, and faststart.
