# Scene Templates

Ready-to-copy scene patterns for common business episode topics. Copy these into your `episode.html` and customize the numbers, labels, and bespoke SVG props.

## Template 1: Hook Scene — Expense Monsters

```javascript
// SCENE: Expense Monsters Chomping Revenue (3-4 seconds)
if (t < 3.0) {
  const lt = t;
  const remaining = Math.round(PK.lerp(PRICE, PROFIT, PK.inOutCubic(PK.prog(lt, 0.4, 2.1))));
  stage.innerHTML = `
    ${PK.pastelBokehStage(t, { bg: "#F5F3FB" })}
    <div style="position:absolute;left:88px;top:68px;">
      <div style="font-size:19px;font-weight:800;letter-spacing:0.24em;color:#64748B;">YOUR BUSINESS • 1 ORDER</div>
      <div style="font-size:56px;font-weight:900;color:#0F172A;">CUSTOMER PAID <span style="color:#16A34A;">${PK.formatINR(PRICE)}</span></div>
    </div>
    <div class="pk-card" style="right:84px;top:64px;padding:18px 34px;border-radius:22px;">
      <div style="font-size:15px;font-weight:800;letter-spacing:0.20em;color:#64748B;">HAATH MEIN BACHA</div>
      <div class="pk-mono" style="font-size:48px;font-weight:900;color:${remaining < 50 ? '#DC2626' : '#0F172A'};">${PK.formatINR(remaining)}</div>
    </div>
    <svg width="1920" height="1080" style="position:absolute;inset:0;">
      ${PK.expenseMonsterSVG("m1", t, { x: 490, y: 635, label: "EXPENSE_1", enterU: PK.prog(lt, 0.08, 0.42), phase: 0.0 })}
      ${PK.expenseMonsterSVG("m2", t, { x: 960, y: 635, label: "EXPENSE_2", enterU: PK.prog(lt, 0.22, 0.42), phase: 1.3 })}
      ${PK.expenseMonsterSVG("m3", t, { x: 1430, y: 635, label: "EXPENSE_3", enterU: PK.prog(lt, 0.36, 0.42), phase: 2.5 })}
    </svg>
    ${PK.pillBadgeHTML("3 EXPENSE MONSTERS", { dot: "#E11D48", x: 88, y: 948, u: PK.prog(lt, 0.15, 0.4) })}
  `;
  return;
}
```

## Template 2: Chai Pe Dialogue Scene

```javascript
// SCENE: Two Characters Discussing Business (3-4 seconds)
if (t < endTime) {
  const lt = t - startTime;
  stage.innerHTML = `
    ${PK.pastelBokehStage(t, { bg: "#FDF3E4" })}
    <div style="position:absolute;top:78px;left:0;right:0;text-align:center;opacity:${PK.outCubic(PK.prog(lt, 0.1, 0.4)).toFixed(3)};">
      <div style="font-size:21px;font-weight:800;letter-spacing:0.28em;color:#78716C;">DIALOGUE_CONTEXT</div>
      <div style="font-size:54px;font-weight:900;color:#1C1917;margin-top:8px;">"MAIN_QUOTE"</div>
    </div>
    <svg width="1920" height="1080" style="position:absolute;inset:0;">
      ${PK.pillCharacterSVG("char1", t, {
        x: 740, y: 690, scale: 1.12,
        outfit: "office_tie", glasses: true, mood: "shocked",
        look: "right", prop: "chai", propSide: "right",
        enterU: PK.prog(lt, 0.05, 0.45), phase: 0.2,
      })}
      ${PK.pillCharacterSVG("char2", t, {
        x: 1180, y: 690, scale: 1.12,
        outfit: "casual_teal", mood: lt < 1.5 ? "talking" : "skeptical",
        speaking: lt < 1.5, look: "left", prop: "chai", propSide: "left",
        enterU: PK.prog(lt, 0.16, 0.45), phase: 1.8,
      })}
    </svg>
    ${PK.pillBadgeHTML("BADGE_TEXT", { dot: "#FACC15", x: 92, y: 944, u: PK.prog(lt, 0.12, 0.42) })}
  `;
  return;
}
```

## Template 3: Breath Reset Card

```javascript
// SCENE: Emerald/Indigo Breath Reset (1.8-2.5 seconds)
if (t < endTime) {
  const lt = t - startTime;
  const countVal = Math.round(PK.lerp(0, TARGET_NUMBER, PK.outCubic(PK.prog(lt, 0.15, 1.35))));
  stage.innerHTML = PK.radialBreathCard(t, lt, {
    theme: "emerald",  // or "indigo" or "orange"
    eyebrow: "SECTION_LABEL",
    htmlTitle: `<span class="pk-mono">${PK.formatINR(countVal)}</span>`,
    fontSize: 132,
    sub: "SUBTITLE_TEXT",
  });
  return;
}
```

## Template 4: P&L Source Card

```javascript
// SCENE: Dot-Grid Paper with Source Card + Rubber Stamp (3-4 seconds)
if (t < endTime) {
  const lt = t - startTime;
  stage.innerHTML = `
    ${PK.dotGridPaperStage(t)}
    ${PK.sourceCardHTML({
      x: 520, y: 175, w: 880,
      eyebrow: "SOURCE • BUSINESS_TYPE P&L",
      title: "Main Heading Text",
      cardU: PK.prog(lt, 0.05, 0.45),
      stamp: lt > 0.75 ? "REAL MATH" : "",
      stampU: PK.prog(lt, 0.75, 0.35),
      rows: [
        { label: "Cost Item 1", value: "- ₹XX", color: "#EF4444", valueColor: "#DC2626" },
        { label: "Cost Item 2", value: "- ₹XX", color: "#F97316", valueColor: "#EA580C" },
        { label: "Net Profit", value: "+ ₹XX (X%)", color: "#22C55E", valueColor: "#15803D" },
      ],
    })}
    ${PK.pillBadgeHTML("SOURCE • VERIFIED", { dot: "#FF5E1A", x: 92, y: 944, u: PK.prog(lt, 0.15, 0.4) })}
  `;
  return;
}
```

## Template 5: Dark HUD + Isometric Diorama

```javascript
// SCENE: Dark Tactical HUD with 3D Diorama (3-5 seconds)
const lt = t - startTime;
stage.innerHTML = `
  ${PK.darkNeonHUDStage(t, { accent: "#AEE636", glow: "rgba(174, 230, 54, 0.15)" })}
  ${PK.telemetryHUDHTML({
    dark: true,
    accent: "#AEE636",
    chapter: "CHAPTER_NUMBER • SECTION_TITLE",
    checklist: [
      { label: "STEP 1", done: true },
      { label: "STEP 2", done: true },
      { label: "STEP 3", done: lt > 0.9 },
    ],
    walletLabel: "METRIC_LABEL",
    walletValue: "₹XX / UNIT",
    walletDanger: false,
    subMetric: "SUB_METRIC_TEXT",
    progressPct: 68,
    timelineRatio: t / window.EPISODE_DURATION,
  })}
  <svg width="1920" height="1080" style="position:absolute;inset:0;z-index:10;">
    <!-- Add your 3D isometric diorama here using PK.isoBoxSVG() -->
    ${PK.isoBoxSVG(-2, -2, 0, 4, 3, 0.2, ["#1E293B", "#0F172A", "#090D16"], 980, 610, 58)}
    ${PK.isoBoxSVG(-1.5, -1.5, 0.2, 3, 2, 2, ["#F8FAFC", "#CBD5E1", "#94A3B8"], 980, 610, 58)}
  </svg>
  ${PK.pillBadgeHTML("BADGE_TEXT", { dot: "#AEE636", x: 88, y: 928, u: PK.prog(lt, 0.25, 0.45) })}
`;
```

## Template 6: Blueprint Thumbnail

```javascript
window.renderThumbnail = function () {
  const centerSVG = `
    <g transform="translate(0, 45)">
      <!-- Your central isometric hero or character SVG here -->
    </g>
  `;
  stage.innerHTML = PK.blueprintThumbnailHTML({
    headline: "SO YOU WANT TO OPEN A [YOUR BUSINESS]?",
    centerSVG,
    // Optional: callouts array of { x, y, text, sub, color, ax1, ay1, ax2, ay2 }
  });
};
```

## Composing a Full Episode

A typical 60-second episode uses 6-8 scenes alternating between all 3 systems:

1. **0-5s** — Hook: Pastel Bokeh + Expense Monsters (grab attention)
2. **5-10s** — Context: Pastel Bokeh + Chai Pe Dialogue (relatable setup)
3. **10-12s** — Breath Reset: Emerald card with spinning counter
4. **12-18s** — Numbers: Dot-Grid Paper + P&L Source Card
5. **18-20s** — Breath Reset: Indigo card with section label
6. **20-28s** — Deep Dive: Dark HUD + Isometric Diorama
7. **28-30s** — Breath Reset: Orange counter card
8. **30-40s** — Resolution: Mix of remaining scenes

**Rules:**
- Never use same background type for consecutive scenes
- Breath resets every 45-75 seconds (shorter for fast-paced content)
- Match SFX cues to visual beats (pop on card appear, coin on rupee show, stamp on reveal)
