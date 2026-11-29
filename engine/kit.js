/**
 * Rupee Explainer Studio — Parametric Visual & Motion-Graphics Component Library (PK)
 *
 * Implements all 3 signature explainer visual modes in deterministic SVG + HTML5/CSS:
 *   Mode A: Dark Tactical Financial HUD (#070908 + topic-keyed neon + 4-corner live telemetry HUD)
 *   Mode B: Warm Tactile Micro-Dot Grid Paper (#F5F0E5 + Source Cards + stamps + grids)
 *   Mode C: Pastel Bokeh Canvas + 3D-Shaded SVG Pill Characters + Expense Monsters + Isometric 3D Worlds + Radial Breath Cards
 */
(function (global) {
  const PK = {};

  // ---------------------------------------------------------------------------
  // 1. Math, Easing & Indian Currency Formatting
  // ---------------------------------------------------------------------------
  PK.clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));
  PK.clamp01 = (v) => Math.max(0, Math.min(1, v));
  PK.lerp = (a, b, u) => a + (b - a) * u;
  PK.prog = (t, start, dur = 0.45) => PK.clamp01((t - start) / Math.max(0.0001, dur));

  PK.outCubic = (u) => 1 - Math.pow(1 - PK.clamp01(u), 3);
  PK.inOutCubic = (u) => {
    const x = PK.clamp01(u);
    return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  };
  // Snappy Paisa Decode UI card / character pop-in spring
  PK.spring = (u, overshoot = 1.28) => {
    const x = PK.clamp01(u);
    if (x === 0 || x === 1) return x;
    const c1 = overshoot;
    const c3 = c1 + 1;
    return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
  };

  // Authentic Indian comma formatting: 140000 -> "1,40,000"
  PK.formatIndianNumber = (n) => {
    const sign = n < 0 ? "-" : "";
    const s = String(Math.round(Math.abs(n)));
    if (s.length <= 3) return sign + s;
    const last3 = s.slice(-3);
    const rest = s.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
    return `${sign}${rest},${last3}`;
  };

  PK.formatINR = (n, prefix = "₹") => `${prefix}${PK.formatIndianNumber(n)}`;

  PK.esc = (str) =>
    String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");

  // Base global styles injected automatically once
  PK.injectBaseCSS = () => {
    if (document.getElementById("pk-base-css")) return;
    const st = document.createElement("style");
    st.id = "pk-base-css";
    st.textContent = `
      * { box-sizing: border-box; margin: 0; padding: 0; user-select: none; }
      html, body {
        width: 1920px; height: 1080px; overflow: hidden;
        font-family: "Plus Jakarta Sans", "Montserrat", "Segoe UI", "Inter", Arial, sans-serif;
        -webkit-font-smoothing: antialiased;
        text-rendering: geometricPrecision;
      }
      #stage {
        position: relative; width: 1920px; height: 1080px; overflow: hidden;
      }
      .pk-mono {
        font-family: "JetBrains Mono", "Cascadia Mono", "Consolas", monospace;
      }
      .pk-pill {
        position: absolute;
        z-index: 25;
        display: inline-flex; align-items: center; gap: 14px;
        background: #FFFFFF;
        padding: 14px 28px;
        border-radius: 999px;
        box-shadow: 0 12px 32px rgba(15, 23, 42, 0.09), 0 2px 6px rgba(15, 23, 42, 0.05);
        font-size: 21px; font-weight: 800; color: #161922;
        letter-spacing: 0.20em; text-transform: uppercase;
        white-space: nowrap;
      }
      .pk-pill-dot {
        width: 13px; height: 13px; border-radius: 50%; flex-shrink: 0;
      }
      .pk-card {
        position: absolute;
        background: #FFFFFF;
        border: 2.5px solid #151821;
        border-radius: 26px;
        box-shadow: 0 18px 42px rgba(20, 24, 33, 0.10), 0 6px 0px rgba(20, 24, 33, 0.08);
      }
      .pk-stamp {
        display: inline-block;
        padding: 8px 20px;
        border: 3.5px solid #FF5E1A;
        border-radius: 10px;
        color: #FF5E1A;
        background: rgba(255, 94, 26, 0.08);
        font-weight: 900;
        font-size: 24px;
        letter-spacing: 0.16em;
        text-transform: uppercase;
      }
    `;
    document.head.appendChild(st);
  };

  // ---------------------------------------------------------------------------
  // 2. Signature Backgrounds (Modes A, B, C + Radial Breath Cards)
  // ---------------------------------------------------------------------------
  PK.pastelBokehStage = (t, opts = {}) => {
    const bg = opts.bg || "#FDF3E4";
    const orbs = opts.orbs || [
      { x: 350, y: 230, r: 230, color: "rgba(251, 211, 95, 0.52)", dx: 28, dy: 18 },
      { x: 1590, y: 260, r: 285, color: "rgba(244, 134, 180, 0.46)", dx: -24, dy: 22 },
      { x: 460, y: 810, r: 335, color: "rgba(251, 169, 98, 0.44)", dx: 22, dy: -20 },
      { x: 1510, y: 840, r: 245, color: "rgba(196, 167, 238, 0.42)", dx: -20, dy: -16 },
    ];
    // Pure zero-blur radial-gradient bokeh orbs: identical Gaussian softness at 4x faster Chromium rasterization!
    const orbHTML = orbs
      .map((o, idx) => {
        const ox = o.x + Math.sin(t * 0.65 + idx * 1.7) * (o.dx || 20);
        const oy = o.y + Math.cos(t * 0.55 + idx * 2.1) * (o.dy || 16);
        const R = o.r * 1.35;
        return `<div style="position:absolute;left:${(ox - R).toFixed(1)}px;top:${(oy - R).toFixed(1)}px;width:${(R * 2).toFixed(0)}px;height:${(R * 2).toFixed(0)}px;border-radius:50%;background:radial-gradient(circle, ${o.color} 0%, rgba(255,255,255,0) 70%);pointer-events:none;"></div>`;
      })
      .join("");
    return `<div style="position:absolute;inset:0;background:${bg};overflow:hidden;">${orbHTML}</div>`;
  };

  PK.dotGridPaperStage = (t, opts = {}) => {
    const bg = opts.bg || "#F5F0E5";
    const shiftX = ((t * (opts.panX ?? 12)) % 36).toFixed(1);
    const shiftY = ((t * (opts.panY ?? 6)) % 36).toFixed(1);
    return `
      <div style="position:absolute;inset:0;background:${bg};overflow:hidden;">
        <svg width="1920" height="1080" style="position:absolute;inset:0;">
          <defs>
            <pattern id="pkDotGrid" x="${shiftX}" y="${shiftY}" width="36" height="36" patternUnits="userSpaceOnUse">
              <circle cx="18" cy="18" r="1.9" fill="rgba(22, 26, 35, 0.14)" />
            </pattern>
            <radialGradient id="pkPaperVig" cx="50%" cy="50%" r="72%">
              <stop offset="55%" stop-color="rgba(245,240,229,0)" />
              <stop offset="100%" stop-color="rgba(185,172,148,0.28)" />
            </radialGradient>
          </defs>
          <rect width="1920" height="1080" fill="url(#pkDotGrid)" />
          <rect width="1920" height="1080" fill="url(#pkPaperVig)" />
        </svg>
      </div>
    `;
  };

  PK.darkNeonHUDStage = (t, opts = {}) => {
    const accent = opts.accent || "#AEE636";
    const glow = opts.glow || "rgba(174, 230, 54, 0.16)";
    const pulse = 0.92 + 0.08 * Math.sin(t * 2.2);
    return `
      <div style="position:absolute;inset:0;background:#070908;overflow:hidden;">
        <div style="position:absolute;left:50%;top:50%;width:1400px;height:960px;transform:translate(-50%,-50%) scale(${pulse.toFixed(3)});border-radius:50%;background:radial-gradient(circle, ${glow} 0%, rgba(7,9,8,0) 68%);pointer-events:none;"></div>
        <svg width="1920" height="1080" style="position:absolute;inset:0;opacity:0.42;">
          <defs>
            <pattern id="pkHudGrid" width="64" height="64" patternUnits="userSpaceOnUse">
              <path d="M 64 0 L 0 0 0 64" fill="none" stroke="rgba(255,255,255,0.05)" stroke-width="1" />
            </pattern>
          </defs>
          <rect width="1920" height="1080" fill="url(#pkHudGrid)" />
          <!-- 4 Corner Camera L-Reticles -->
          <path d="M 48 86 L 48 48 L 86 48" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2.5"/>
          <path d="M 1834 48 L 1872 48 L 1872 86" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2.5"/>
          <path d="M 48 994 L 48 1032 L 86 1032" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2.5"/>
          <path d="M 1834 1032 L 1872 1032 L 1872 994" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="2.5"/>
          <circle cx="48" cy="48" r="4" fill="${accent}" />
          <circle cx="1872" cy="48" r="4" fill="${accent}" />
          <circle cx="48" cy="1032" r="4" fill="${accent}" />
          <circle cx="1872" cy="1032" r="4" fill="${accent}" />
        </svg>
      </div>
    `;
  };

  // Full-Bleed Radial Gradient "Breath" / Retention Reset Card
  PK.radialBreathCard = (t, localT, opts = {}) => {
    const theme = opts.theme || "emerald"; // emerald | indigo | midnight
    const palettes = {
      emerald: ["#19A170", "#075338"],
      indigo: ["#2E1B69", "#0B061E"],
      midnight: ["#191E4D", "#060714"],
      orange: ["#FF6B1A", "#7C2305"],
    };
    const [cCenter, cEdge] = palettes[theme] || palettes.emerald;
    const u = PK.spring(PK.prog(localT, 0.0, 0.42), 1.16);
    const eyebrowU = PK.outCubic(PK.prog(localT, 0.05, 0.35));

    return `
      <div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 48%, ${cCenter} 0%, ${cEdge} 88%);display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:80px;">
        ${
          opts.eyebrow
            ? `<div style="opacity:${eyebrowU.toFixed(3)};transform:translateY(${((1 - eyebrowU) * 18).toFixed(1)}px);color:rgba(255,255,255,0.78);font-size:24px;font-weight:700;letter-spacing:0.36em;text-transform:uppercase;margin-bottom:28px;">${PK.esc(opts.eyebrow)}</div>`
            : ""
        }
        <div style="transform:scale(${(0.86 + 0.14 * u).toFixed(4)});opacity:${PK.clamp01(localT / 0.2).toFixed(3)};color:#FFFFFF;font-size:${opts.fontSize || 98}px;font-weight:900;line-height:1.06;letter-spacing:${opts.wideTrack ? "0.28em" : "-0.02em"};text-transform:uppercase;">
          ${opts.htmlTitle || PK.esc(opts.title || "")}
        </div>
        ${
          opts.sub
            ? `<div style="margin-top:28px;opacity:${PK.outCubic(PK.prog(localT, 0.22, 0.38)).toFixed(3)};color:rgba(255,255,255,0.85);font-size:30px;font-weight:600;letter-spacing:0.08em;">${PK.esc(opts.sub)}</div>`
            : ""
        }
      </div>
    `;
  };

  // ---------------------------------------------------------------------------
  // 3. Parametric 3D-Shaded Glossy SVG Pill Characters & Expense Monsters
  //    (Exact match to @PaisaDecodeHQ Petrol Pumps 7:22 & 0:06 aesthetic!)
  // ---------------------------------------------------------------------------
  PK.pillCharacterSVG = (id, t, opts = {}) => {
    const x = opts.x ?? 720;
    const y = opts.y ?? 640; // center of torso
    const scale = opts.scale ?? 1.0;
    const enterU = opts.enterU ?? 1.0;
    const sp = PK.spring(enterU, 1.24);
    const bobY = Math.sin(t * 2.6 + (opts.phase || 0)) * 5.5;

    const skinLight = opts.skinLight || "#DDA17A";
    const skinMid = opts.skinMid || "#C4835B";
    const skinDark = opts.skinDark || "#9B5E3A";

    const outfit = opts.outfit || "casual_teal"; // office_tie | casual_teal | casual_orange | casual_indigo | sari_mummy | gamer_hoodie | kurta_saffron | chef_white
    const torsoPalettes = {
      office_tie: ["#FFFFFF", "#E7ECF3", "#C7D0DF"],
      casual_teal: ["#43D3C5", "#1BA89B", "#0F766E"],
      casual_orange: ["#FF8A4C", "#F95E16", "#C23B06"],
      casual_indigo: ["#818CF8", "#4F46E5", "#312E81"],
      sari_mummy: ["#F43F5E", "#BE123C", "#881337"],
      gamer_hoodie: ["#334155", "#1E293B", "#0F172A"],
      kurta_saffron: ["#FBBF24", "#D97706", "#92400E"],
      chef_white: ["#FFFFFF", "#F1F5F9", "#CBD5E1"],
    };
    const [tLight, tMid, tDark] = torsoPalettes[outfit] || torsoPalettes.casual_teal;

    const mood = opts.mood || "talking"; // talking | shocked | happy | skeptical | worried | angry | sad
    const lookX = opts.look === "left" ? -5 : opts.look === "right" ? 5 : 0;
    const lookY = opts.look === "up" ? -4 : 0;
    // Natural blink every ~3.4s
    const blinkCycle = (t + (opts.phase || 0) * 0.7) % 3.4;
    const isBlinking = blinkCycle > 3.26 && blinkCycle < 3.38;

    // Mouth SVG by mood
    let mouthSVG = "";
    if (mood === "shocked") {
      mouthSVG = `<ellipse cx="0" cy="-108" rx="18" ry="${19 + Math.sin(t * 8) * 2}" fill="#651A1A" />`;
    } else if (mood === "skeptical") {
      mouthSVG = `<rect x="-15" y="-108" width="30" height="7" rx="3.5" fill="#651A1A" />`;
    } else if (mood === "happy") {
      mouthSVG = `<path d="M -18 -112 Q 0 -92 18 -112" fill="none" stroke="#651A1A" stroke-width="6" stroke-linecap="round" />`;
    } else if (mood === "worried" || mood === "sad" || mood === "angry") {
      mouthSVG = `<path d="M -17 -98 Q 0 -114 17 -98" fill="none" stroke="#651A1A" stroke-width="5.5" stroke-linecap="round" />`;
    } else {
      // talking
      const openH = opts.speaking ? 7 + Math.abs(Math.sin(t * 13.5)) * 13 : 7;
      mouthSVG = `<rect x="-15" y="${-106 - openH * 0.5}" width="30" height="${openH.toFixed(1)}" rx="${Math.min(12, openH * 0.5).toFixed(1)}" fill="#651A1A" />`;
    }

    // Hair & Headwear
    const hairStyle = opts.hair || (outfit === "sari_mummy" ? "bun_bindi" : "classic");
    let hairSVG = "";
    if (hairStyle === "bun_bindi") {
      hairSVG = `
        <circle cx="0" cy="-232" r="34" fill="#1F1D24" />
        <path d="M -86 -166 C -88 -232, 88 -232, 86 -166 C 62 -198, -62 -198, -86 -166 Z" fill="#232028" />
        <circle cx="0" cy="-164" r="6.5" fill="#DC2626" />
      `;
    } else {
      hairSVG = `
        <path d="M -86 -162 C -90 -238, 90 -238, 86 -162 C 66 -198, 22 -208, -18 -202 C -54 -198, -72 -184, -86 -162 Z" fill="#232028" />
        <ellipse cx="-18" cy="-208" rx="34" ry="8" transform="rotate(-10 -18 -208)" fill="rgba(255,255,255,0.12)" />
      `;
    }

    // Glasses
    const glassesSVG = opts.glasses
      ? `
        <g transform="translate(0, -148)">
          <circle cx="-26" cy="0" r="23" fill="rgba(255,255,255,0.12)" stroke="#4A2E1B" stroke-width="6" />
          <circle cx="26" cy="0" r="23" fill="rgba(255,255,255,0.12)" stroke="#4A2E1B" stroke-width="6" />
          <line x1="-3" y1="0" x2="3" y2="0" stroke="#4A2E1B" stroke-width="6" />
        </g>
      `
      : "";

    // Outfit Overlay Details (Tie + Notebook, Sari Pallu, Headphones)
    let outfitDetailSVG = "";
    if (outfit === "office_tie") {
      outfitDetailSVG = `
        <!-- Red Polygon Tie -->
        <polygon points="-9,-62 9,-62 6,-42 -6,-42" fill="#DC2626" />
        <polygon points="-6,-42 6,-42 13,56 0,76 -13,56" fill="#EF4444" />
        <!-- Blue Pocket Notebook -->
        <rect x="20" y="-22" width="38" height="48" rx="7" fill="#FFFFFF" stroke="#2563EB" stroke-width="4.5" />
        <line x1="28" y1="-10" x2="50" y2="-10" stroke="#2563EB" stroke-width="4" stroke-linecap="round" />
      `;
    } else if (outfit === "sari_mummy") {
      outfitDetailSVG = `
        <path d="M -72 -45 L 55 82 L 82 82 L 82 40 L -42 -64 Z" fill="#FACC15" opacity="0.92" />
        <path d="M -64 -52 L 66 78" stroke="#FFFFFF" stroke-width="4" opacity="0.55" />
      `;
    } else if (outfit === "gamer_hoodie" || opts.headphones) {
      outfitDetailSVG = `
        <path d="M -92 -152 C -96 -248, 96 -248, 92 -152" fill="none" stroke="#FF6B1A" stroke-width="11" stroke-linecap="round" />
        <rect x="-102" y="-168" width="18" height="40" rx="9" fill="#FF6B1A" />
        <rect x="84" y="-168" width="18" height="40" rx="9" fill="#FF6B1A" />
      `;
    } else if (outfit === "chef_white") {
      outfitDetailSVG = `
        <circle cx="-18" cy="-22" r="4" fill="#334155" />
        <circle cx="-18" cy="12" r="4" fill="#334155" />
        <circle cx="18" cy="-22" r="4" fill="#334155" />
        <circle cx="18" cy="12" r="4" fill="#334155" />
      `;
    }

    // Hand Prop (Chai cup with steam, Gold Rupee Coin, Phone, Fuel Nozzle)
    const propSide = opts.propSide === "left" ? -1 : 1;
    const propX = propSide * 136;
    const propY = -36 + Math.sin(t * 3.1) * 4;
    let propSVG = "";
    if (opts.prop === "chai") {
      const sOff = (t * 18) % 16;
      propSVG = `
        <g transform="translate(${propX}, ${propY})">
          <polygon points="-18,-22 18,-22 13,22 -13,22" fill="rgba(255,255,255,0.88)" stroke="#CBD5E1" stroke-width="2.5" />
          <polygon points="-15,-10 15,-10 12,20 -12,20" fill="#B46535" />
          <path d="M -6 ${-28 - sOff * 0.4} Q -10 ${-38 - sOff * 0.4} -5 ${-46 - sOff * 0.4}" fill="none" stroke="#D97706" stroke-width="2.5" opacity="${(1 - sOff / 16).toFixed(2)}" stroke-linecap="round" />
          <path d="M 6 ${-26 - sOff * 0.3} Q 10 ${-36 - sOff * 0.3} 5 ${-44 - sOff * 0.3}" fill="none" stroke="#D97706" stroke-width="2.5" opacity="${(1 - sOff / 16).toFixed(2)}" stroke-linecap="round" />
        </g>
      `;
    } else if (opts.prop === "coin") {
      propSVG = `
        <g transform="translate(${propX}, ${propY - 12})">
          <circle cx="0" cy="0" r="28" fill="#F59E0B" stroke="#B45309" stroke-width="4" />
          <circle cx="0" cy="0" r="21" fill="#FBBF24" />
          <text x="0" y="10" text-anchor="middle" font-size="28" font-weight="900" fill="#78350F">₹</text>
        </g>
      `;
    } else if (opts.prop === "phone") {
      propSVG = `
        <g transform="translate(${propX}, ${propY - 6}) rotate(${propSide * -12})">
          <rect x="-17" y="-30" width="34" height="60" rx="7" fill="#0F172A" stroke="#38BDF8" stroke-width="2.5" />
          <rect x="-12" y="-22" width="24" height="42" rx="3" fill="#38BDF8" opacity="0.85" />
        </g>
      `;
    } else if (opts.prop === "laptop") {
      propSVG = `
        <g transform="translate(${propX}, ${propY + 6}) rotate(${propSide * -6})">
          <rect x="-26" y="-22" width="52" height="34" rx="4" fill="#1E293B" stroke="#94A3B8" stroke-width="2.5" />
          <rect x="-21" y="-17" width="42" height="24" rx="2" fill="#38BDF8" opacity="0.85" />
          <polygon points="-32,12 32,12 38,20 -38,20" fill="#CBD5E1" />
        </g>
      `;
    }

    // Eyebrows
    const browLift = mood === "shocked" ? -10 : mood === "worried" || mood === "sad" ? -5 : 0;
    const eyebrowsSVG = mood === "angry"
      ? `
        <line x1="-42" y1="-178" x2="-12" y2="-166" stroke="#232028" stroke-width="6" stroke-linecap="round" />
        <line x1="42" y1="-178" x2="12" y2="-166" stroke="#232028" stroke-width="6" stroke-linecap="round" />
      `
      : `
        <path d="M -42 ${-172 + browLift} Q -26 ${-182 + browLift} -12 ${-172 + browLift}" fill="none" stroke="#232028" stroke-width="5.5" stroke-linecap="round" />
        <path d="M 12 ${-172 + browLift} Q 26 ${-182 + browLift} 42 ${-172 + browLift}" fill="none" stroke="#232028" stroke-width="5.5" stroke-linecap="round" />
      `;

    const eyesSVG = isBlinking
      ? `
        <line x1="-40" y1="-148" x2="-12" y2="-148" stroke="#232028" stroke-width="5" stroke-linecap="round" />
        <line x1="12" y1="-148" x2="40" y2="-148" stroke="#232028" stroke-width="5" stroke-linecap="round" />
      `
      : `
        <circle cx="-26" cy="-148" r="16" fill="#FFFFFF" />
        <circle cx="26" cy="-148" r="16" fill="#FFFFFF" />
        <circle cx="${-26 + lookX}" cy="${-148 + lookY}" r="9.5" fill="#18181B" />
        <circle cx="${26 + lookX}" cy="${-148 + lookY}" r="9.5" fill="#18181B" />
        <circle cx="${-23 + lookX}" cy="${-152 + lookY}" r="3.2" fill="#FFFFFF" />
        <circle cx="${29 + lookX}" cy="${-152 + lookY}" r="3.2" fill="#FFFFFF" />
      `;

    return `
      <g transform="translate(${x}, ${(y + bobY + (1 - sp) * 140).toFixed(1)}) scale(${(scale * sp).toFixed(4)})">
        <defs>
          <radialGradient id="skin_${id}" cx="38%" cy="32%" r="68%">
            <stop offset="0%" stop-color="${skinLight}" />
            <stop offset="62%" stop-color="${skinMid}" />
            <stop offset="100%" stop-color="${skinDark}" />
          </radialGradient>
          <radialGradient id="torso_${id}" cx="36%" cy="28%" r="72%">
            <stop offset="0%" stop-color="${tLight}" />
            <stop offset="58%" stop-color="${tMid}" />
            <stop offset="100%" stop-color="${tDark}" />
          </radialGradient>
          <linearGradient id="leg_${id}" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stop-color="#1E1B2E" />
            <stop offset="50%" stop-color="#433D5E" />
            <stop offset="100%" stop-color="#191626" />
          </linearGradient>
        </defs>

        <!-- Ground Soft Shadow -->
        <ellipse cx="0" cy="158" rx="88" ry="14" fill="rgba(15, 23, 42, 0.12)" />

        <!-- Legs -->
        <rect x="-42" y="78" width="34" height="78" rx="14" fill="url(#leg_${id})" />
        <rect x="8" y="78" width="34" height="78" rx="14" fill="url(#leg_${id})" />

        <!-- Glossy 3D Capsule Torso -->
        <rect x="-82" y="-64" width="164" height="154" rx="52" fill="url(#torso_${id})" />
        <ellipse cx="-26" cy="-24" rx="44" ry="22" fill="rgba(255,255,255,0.16)" />
        ${outfitDetailSVG}

        <!-- Detached 3D Capsule Arms + Hands -->
        <rect x="-112" y="-54" width="32" height="114" rx="16" fill="url(#torso_${id})" />
        <circle cx="-96" cy="64" r="17" fill="url(#skin_${id})" />
        <rect x="80" y="-54" width="32" height="114" rx="16" fill="url(#torso_${id})" />
        <circle cx="96" cy="64" r="17" fill="url(#skin_${id})" />

        <!-- Ears & 3D Spherical Head -->
        <circle cx="-86" cy="-144" r="15" fill="${skinMid}" />
        <circle cx="86" cy="-144" r="15" fill="${skinMid}" />
        <ellipse cx="0" cy="-148" rx="86" ry="78" fill="url(#skin_${id})" />
        <!-- Rosy Cheek Glows -->
        <circle cx="-52" cy="-124" r="16" fill="rgba(239, 68, 68, 0.18)" />
        <circle cx="52" cy="-124" r="16" fill="rgba(239, 68, 68, 0.18)" />

        ${hairSVG}
        ${eyebrowsSVG}
        ${eyesSVG}
        ${glassesSVG}
        ${mouthSVG}
        ${propSVG}
      </g>
    `;
  };

  // Glossy Red Horned Expense Monster eating Gold Rupee Coins (Petrol Pumps 0:06 Hook!)
  PK.expenseMonsterSVG = (id, t, opts = {}) => {
    const x = opts.x ?? 520;
    const y = opts.y ?? 580;
    const scale = opts.scale ?? 1.0;
    const sp = PK.spring(opts.enterU ?? 1.0, 1.3);
    const chomp = Math.abs(Math.sin(t * 7.5 + (opts.phase || 0))) * 16;
    const colorTop = opts.colorTop || "#FB7185";
    const colorMid = opts.colorMid || "#E11D48";
    const colorBot = opts.colorBot || "#881337";
    const label = opts.label || "RENT";

    // Coin flying into mouth
    const coinCycle = (t * 1.6 + (opts.phase || 0) * 0.35) % 1.0;
    const coinY = -165 + coinCycle * 125;
    const coinScale = 1 - coinCycle * 0.45;

    return `
      <g transform="translate(${x}, ${(y + (1 - sp) * 120).toFixed(1)}) scale(${(scale * sp).toFixed(4)})">
        <defs>
          <radialGradient id="mon_${id}" cx="35%" cy="28%" r="72%">
            <stop offset="0%" stop-color="${colorTop}" />
            <stop offset="58%" stop-color="${colorMid}" />
            <stop offset="100%" stop-color="${colorBot}" />
          </radialGradient>
        </defs>
        <ellipse cx="0" cy="136" rx="92" ry="15" fill="rgba(15, 23, 42, 0.14)" />
        <!-- Horns -->
        <path d="M -64 -92 Q -88 -148 -44 -136 Z" fill="#9F1239" />
        <path d="M 64 -92 Q 88 -148 44 -136 Z" fill="#9F1239" />
        <!-- 3D Pill Monster Body -->
        <rect x="-94" y="-110" width="188" height="232" rx="84" fill="url(#mon_${id})" />
        <ellipse cx="-32" cy="-68" rx="38" ry="18" fill="rgba(255,255,255,0.22)" />
        <!-- Angry Eyes -->
        <circle cx="-34" cy="-54" r="18" fill="#FFFFFF" />
        <circle cx="34" cy="-54" r="18" fill="#FFFFFF" />
        <circle cx="-30" cy="-52" r="9" fill="#111827" />
        <circle cx="30" cy="-52" r="9" fill="#111827" />
        <line x1="-54" y1="-78" x2="-14" y2="-64" stroke="#4C0519" stroke-width="7" stroke-linecap="round" />
        <line x1="54" y1="-78" x2="14" y2="-64" stroke="#4C0519" stroke-width="7" stroke-linecap="round" />
        <!-- Chomping Mouth + Fangs -->
        <rect x="-56" y="${(-14 - chomp * 0.4).toFixed(1)}" width="112" height="${(34 + chomp).toFixed(1)}" rx="18" fill="#4C0519" />
        <polygon points="-36,${(-14 - chomp * 0.4).toFixed(1)} -22,${(-14 - chomp * 0.4).toFixed(1)} -29,${(4 - chomp * 0.4).toFixed(1)}" fill="#FFFFFF" />
        <polygon points="22,${(-14 - chomp * 0.4).toFixed(1)} 36,${(-14 - chomp * 0.4).toFixed(1)} 29,${(4 - chomp * 0.4).toFixed(1)}" fill="#FFFFFF" />
        <!-- Flying Gold Rupee Coin -->
        ${
          opts.eatCoins !== false
            ? `<g transform="translate(0, ${coinY.toFixed(1)}) scale(${coinScale.toFixed(3)})" opacity="${(1 - coinCycle * 0.7).toFixed(2)}">
                <circle cx="0" cy="0" r="24" fill="#F59E0B" stroke="#B45309" stroke-width="3.5" />
                <text x="0" y="9" text-anchor="middle" font-size="24" font-weight="900" fill="#78350F">₹</text>
              </g>`
            : ""
        }
        <!-- Monster Belly Label Badge -->
        <rect x="-78" y="48" width="156" height="42" rx="21" fill="rgba(255,255,255,0.95)" />
        <text x="0" y="76" text-anchor="middle" font-size="19" font-weight="900" letter-spacing="1.6" fill="#881337">${PK.esc(label)}</text>
      </g>
    `;
  };

  // ---------------------------------------------------------------------------
  // 4. Floating Pill Badges, Persistent Telemetry HUD & Source Cards
  // ---------------------------------------------------------------------------
  PK.pillBadgeHTML = (text, opts = {}) => {
    const dot = opts.dot || "#FACC15";
    const x = opts.x ?? 88;
    const y = opts.y ?? 940;
    const u = PK.spring(opts.u ?? 1.0, 1.2);
    return `
      <div class="pk-pill" style="left:${x}px;top:${y}px;transform:translateY(${((1 - u) * 32).toFixed(1)}px) scale(${(0.88 + 0.12 * u).toFixed(4)});opacity:${PK.clamp01(u * 1.4).toFixed(3)};">
        <span class="pk-pill-dot" style="background:${dot};box-shadow:0 0 10px ${dot};"></span>
        <span>${PK.esc(text)}</span>
      </div>
    `;
  };

  // Persistent 4-Corner Telemetry HUD (Turf Business / PS5 Café style)
  PK.telemetryHUDHTML = (opts = {}) => {
    const accent = opts.accent || "#AEE636";
    const dark = opts.dark !== false;
    const fg = dark ? "#FFFFFF" : "#151821";
    const muted = dark ? "rgba(255,255,255,0.58)" : "rgba(21,24,33,0.58)";
    const panelBg = dark ? "rgba(18, 24, 20, 0.82)" : "rgba(255, 255, 255, 0.92)";
    const borderCol = dark ? "rgba(174, 230, 54, 0.42)" : "rgba(21, 24, 33, 0.18)";

    const checks = (opts.checklist || []).map((item) => {
      const box = item.done
        ? `<span style="display:inline-flex;align-items:center;justify-content:center;width:22px;height:22px;border-radius:6px;background:${accent};color:#090D08;font-weight:900;font-size:15px;">✓</span>`
        : `<span style="display:inline-block;width:22px;height:22px;border-radius:6px;border:2px solid ${muted};"></span>`;
      return `<div style="display:flex;align-items:center;gap:10px;font-size:16px;font-weight:700;letter-spacing:0.12em;color:${item.done ? fg : muted};text-transform:uppercase;">${box}<span>${PK.esc(item.label)}</span></div>`;
    }).join("");

    const pct = PK.clamp(opts.progressPct ?? 0, 0, 100);
    const brand = opts.brand !== undefined ? opts.brand : "RUPEE STUDIO";

    return `
      <!-- Top-Left Brand + Chapter + Live Checklist -->
      <div style="position:absolute;left:72px;top:62px;display:flex;flex-direction:column;gap:12px;z-index:20;">
        <div style="display:flex;align-items:center;gap:14px;">
          ${brand ? `<span style="font-weight:900;font-size:20px;letter-spacing:0.22em;color:${fg};">${PK.esc(brand)}<span style="color:${accent};">.</span></span>` : ""}
          ${opts.chapter ? `<span class="pk-mono" style="font-size:16px;font-weight:700;color:${accent};letter-spacing:0.14em;">${PK.esc(opts.chapter)}</span>` : ""}
        </div>
        <div style="width:280px;height:2px;background:${borderCol};"></div>
        ${checks ? `<div style="display:flex;flex-direction:column;gap:8px;margin-top:4px;">${checks}</div>` : ""}
      </div>

      <!-- Top-Right Live Wallet ("JEB MEIN: ₹...") + Payback Bar -->
      <div style="position:absolute;right:72px;top:60px;background:${panelBg};border:2px solid ${accent};border-radius:20px;padding:16px 26px;min-width:310px;z-index:20;box-shadow:0 12px 30px rgba(0,0,0,0.18);">
        <div style="font-size:14px;font-weight:800;letter-spacing:0.20em;color:${muted};text-transform:uppercase;">${PK.esc(opts.walletLabel || "JEB MEIN BACHA")}</div>
        <div class="pk-mono" style="font-size:38px;font-weight:900;color:${opts.walletDanger ? "#FF4D4D" : accent};margin-top:2px;">${PK.esc(opts.walletValue || "₹???")}</div>
        ${
          opts.subMetric
            ? `<div style="margin-top:10px;">
                <div style="display:flex;justify-content:space-between;gap:18px;font-size:13px;font-weight:800;letter-spacing:0.14em;color:${muted};margin-bottom:6px;">
                  <span>${PK.esc(opts.subMetric)}</span><span>${pct.toFixed(0)}%</span>
                </div>
                <div style="width:100%;height:7px;background:rgba(128,128,128,0.25);border-radius:99px;overflow:hidden;">
                  <div style="width:${pct}%;height:100%;background:${accent};border-radius:99px;"></div>
                </div>
              </div>`
            : ""
        }
      </div>

      <!-- Bottom Hairline Timeline -->
      ${
        opts.timelineRatio !== undefined
          ? `<div style="position:absolute;left:72px;right:72px;bottom:34px;height:4px;background:rgba(128,128,128,0.22);border-radius:99px;z-index:20;">
              <div style="width:${(PK.clamp01(opts.timelineRatio) * 100).toFixed(2)}%;height:100%;background:${accent};border-radius:99px;"></div>
            </div>`
          : ""
      }
    `;
  };

  // Source / Case-Study Card with tilted "REAL" Rubber Stamp (PS5 Café 0:20 style!)
  PK.sourceCardHTML = (opts = {}) => {
    const x = opts.x ?? 560;
    const y = opts.y ?? 250;
    const w = opts.w ?? 800;
    const cardU = PK.spring(opts.cardU ?? 1.0, 1.22);
    const stampU = PK.spring(opts.stampU ?? 1.0, 1.45);
    const rows = (opts.rows || []).map((r, idx) => {
      const fillU = PK.outCubic(PK.clamp01((opts.cardU ?? 1) * 1.4 - idx * 0.15));
      return `
        <div style="display:flex;align-items:center;justify-content:space-between;padding:16px 20px;background:#F8FAFC;border-radius:14px;border:1.5px solid #E2E8F0;">
          <div style="display:flex;align-items:center;gap:14px;">
            <span style="width:12px;height:12px;border-radius:50%;background:${r.color || "#FF5E1A"};"></span>
            <span style="font-size:24px;font-weight:700;color:#1E293B;">${PK.esc(r.label)}</span>
          </div>
          <span class="pk-mono" style="font-size:28px;font-weight:900;color:${r.valueColor || "#0F172A"};opacity:${fillU.toFixed(2)};">${PK.esc(r.value)}</span>
        </div>
      `;
    }).join("");

    return `
      <div class="pk-card" style="left:${x}px;top:${y}px;width:${w}px;padding:38px 44px;transform:translateY(${((1 - cardU) * 60).toFixed(1)}px) scale(${(0.9 + 0.1 * cardU).toFixed(4)});opacity:${PK.clamp01(cardU * 1.5).toFixed(3)};">
        <div style="${opts.stamp ? "padding-right:225px;" : ""}">
          <div style="font-size:17px;font-weight:800;letter-spacing:0.24em;color:#64748B;text-transform:uppercase;margin-bottom:10px;">${PK.esc(opts.eyebrow || "SOURCE • OWNER DATA")}</div>
          <div style="font-size:38px;font-weight:900;color:#0F172A;line-height:1.18;margin-bottom:26px;">${PK.esc(opts.title || "Asli Business Numbers")}</div>
        </div>
        <div style="display:flex;flex-direction:column;gap:14px;">${rows}</div>
        ${
          opts.stamp
            ? `<div style="position:absolute;right:36px;top:34px;transform:rotate(-7deg) scale(${(1.6 - 0.6 * stampU).toFixed(3)});opacity:${PK.clamp01(stampU * 1.8).toFixed(3)};">
                <span class="pk-stamp" style="border-color:${opts.stampColor || "#FF5E1A"};color:${opts.stampColor || "#FF5E1A"};">${PK.esc(opts.stamp)}</span>
              </div>`
            : ""
        }
      </div>
    `;
  };

  // ---------------------------------------------------------------------------
  // 5. Top-Down 3D Isometric World Primitives (Petrol Pumps / Gaming Café Dioramas)
  // ---------------------------------------------------------------------------
  PK.isoPoint = (gx, gy, gz = 0, originX = 960, originY = 560, tile = 64) => ({
    x: originX + (gx - gy) * tile * 0.866,
    y: originY + (gx + gy) * tile * 0.5 - gz * tile,
  });

  // Extruded 3D Isometric Prism (buildings, canopies, counters, cars, podiums)
  PK.isoBoxSVG = (gx, gy, gz, wx, wy, wz, colors, originX = 960, originY = 560, tile = 64) => {
    const p = (x, y, z) => PK.isoPoint(x, y, z, originX, originY, tile);
    const t0 = p(gx, gy, gz + wz);
    const t1 = p(gx + wx, gy, gz + wz);
    const t2 = p(gx + wx, gy + wy, gz + wz);
    const t3 = p(gx, gy + wy, gz + wz);
    const b1 = p(gx + wx, gy, gz);
    const b2 = p(gx + wx, gy + wy, gz);
    const b3 = p(gx, gy + wy, gz);

    const pts = (arr) => arr.map((pt) => `${pt.x.toFixed(1)},${pt.y.toFixed(1)}`).join(" ");
    const [topCol, leftCol, rightCol] = colors || ["#FFFFFF", "#CBD5E1", "#94A3B8"];
    return `
      <g>
        <polygon points="${pts([t3, t2, b2, b3])}" fill="${leftCol}" />
        <polygon points="${pts([t1, t2, b2, b1])}" fill="${rightCol}" />
        <polygon points="${pts([t0, t1, t2, t3])}" fill="${topCol}" />
      </g>
    `;
  };

  // ---------------------------------------------------------------------------
  // 6. Signature Blueprint Thumbnail Renderer ("SO YOU WANT TO OPEN A ...")
  // ---------------------------------------------------------------------------
  PK.blueprintThumbnailHTML = (opts = {}) => {
    const headline = opts.headline || "SO YOU WANT TO OPEN A CLOUD KITCHEN?";
    const callouts = opts.callouts || [
      { x: 120, y: 300, text: "SETUP COST?", sub: "₹6–8 LAKH", color: "#111827", ax1: 465, ay1: 350, ax2: 675, ay2: 470 },
      { x: 120, y: 735, text: "APP CUT = 32%", sub: "HAR ORDER PE!", color: "#DC2626", ax1: 485, ay1: 760, ax2: 690, ay2: 640 },
      { x: 1380, y: 300, text: "IDLE HOURS", sub: "= ₹0 REVENUE", color: "#EA580C", ax1: 1350, ay1: 355, ax2: 1185, ay2: 470 },
      { x: 1380, y: 735, text: "ASLI PROFIT?", sub: "SIRF ₹18 / BOX!", color: "#DC2626", ax1: 1350, ay1: 760, ax2: 1185, ay2: 650 },
    ];

    const arrowsSVG = callouts.map((c, i) => {
      const mx = (c.ax1 + c.ax2) * 0.5;
      const my = Math.min(c.ay1, c.ay2) - 48 + (i % 2) * 96;
      return `
        <path d="M ${c.ax1} ${c.ay1} Q ${mx} ${my} ${c.ax2} ${c.ay2}" fill="none" stroke="#111827" stroke-width="6.5" stroke-linecap="round" marker-end="url(#pkThumbArrow)" />
      `;
    }).join("");

    const labelsHTML = callouts.map((c) => `
      <div style="position:absolute;left:${c.x}px;top:${c.y}px;max-width:420px;">
        <div style="font-size:44px;font-weight:900;color:${c.color};line-height:1.05;letter-spacing:-0.02em;text-transform:uppercase;">${PK.esc(c.text)}</div>
        ${c.sub ? `<div style="display:inline-block;margin-top:8px;background:#FEF2F2;border:2.5px solid ${c.color};padding:4px 16px;border-radius:10px;font-size:32px;font-weight:900;color:${c.color};">${PK.esc(c.sub)}</div>` : ""}
      </div>
    `).join("");

    return `
      <div style="position:absolute;inset:0;background:#F4F6F9;overflow:hidden;">
        <svg width="1920" height="1080" style="position:absolute;inset:0;">
          <defs>
            <pattern id="pkBlueGrid" width="40" height="40" patternUnits="userSpaceOnUse">
              <path d="M 40 0 L 0 0 0 40" fill="none" stroke="rgba(15, 23, 42, 0.06)" stroke-width="1.5" />
            </pattern>
            <marker id="pkThumbArrow" markerWidth="10" markerHeight="10" refX="7" refY="5" orient="auto">
              <path d="M 0 0 L 10 5 L 0 10 z" fill="#111827" />
            </marker>
          </defs>
          <rect width="1920" height="1080" fill="url(#pkBlueGrid)" />
          ${opts.centerSVG || ""}
          ${arrowsSVG}
        </svg>

        <!-- Top Bold Condensed Headline Banner -->
        <div style="position:absolute;left:80px;right:80px;top:54px;text-align:center;">
          <div style="display:inline-block;background:#111827;color:#FFFFFF;padding:16px 46px;border-radius:18px;font-size:64px;font-weight:900;letter-spacing:-0.02em;text-transform:uppercase;box-shadow:0 16px 36px rgba(0,0,0,0.16);">
            ${PK.esc(headline)}
          </div>
        </div>

        ${labelsHTML}
      </div>
    `;
  };

  // ---------------------------------------------------------------------------
  // 7. Editorial Documentary & 9:16 Shorts Motion Helpers (Zero-Clutter)
  // ---------------------------------------------------------------------------

  /**
   * Word-by-word live captions for 9:16 Shorts (symmetrically centered in safe zone).
   * Accepts chunks: [{ start, end, words: [{ s, e, w }] }]
   * or a flat word list [{ s, e, w }] (auto-grouped into 4-word phrases).
   */
  PK.liveCaptionHTML = (input, t, opts = {}) => {
    const bottom = opts.bottom ?? 510;
    const accent = opts.accent || "#F59E0B";
    const fontSize = opts.fontSize || 34;

    let chunks = [];
    if (Array.isArray(input) && input.length > 0) {
      if (input[0].words) {
        chunks = input;
      } else {
        const size = opts.wordsPerChunk || 4;
        for (let i = 0; i < input.length; i += size) {
          const slice = input.slice(i, i + size);
          chunks.push({ start: slice[0].s, end: slice[slice.length - 1].e, words: slice });
        }
      }
    }

    const active = chunks.find((c) => t >= c.start && t <= c.end + 0.12);
    if (!active) return "";

    const wordsHTML = active.words
      .map((item) => {
        const isCurrent = t >= item.s && t <= item.e + 0.05;
        const isPast = t > item.e + 0.05;
        const color = isCurrent ? accent : isPast ? "#F8FAFC" : "#94A3B8";
        const scale = isCurrent ? "scale(1.08)" : "scale(1)";
        const shadow = isCurrent ? `0 0 18px rgba(245, 158, 11, 0.45)` : "none";
        return `<span style="display:inline-block;margin:0 6px;color:${color};transform:${scale};text-shadow:${shadow};">${PK.esc(item.w)}</span>`;
      })
      .join("");

    return `
      <div style="position:absolute;bottom:${bottom}px;left:56px;right:56px;text-align:center;z-index:60;">
        <div style="display:inline-block;background:rgba(11,13,16,0.92);border:2px solid rgba(245,158,11,0.55);padding:16px 28px;border-radius:18px;box-shadow:0 18px 44px rgba(0,0,0,0.65);">
          <div style="font-size:${fontSize}px;font-weight:900;line-height:1.35;">${wordsHTML}</div>
        </div>
      </div>
    `;
  };

  /**
   * Smooth Ken Burns zoom/pan image container with dark editorial vignette.
   */
  PK.kenBurnsImageHTML = (src, localT, dur = 6.0, opts = {}) => {
    const u = PK.clamp01(localT / Math.max(0.1, dur));
    const z0 = opts.zoomStart ?? 1.02;
    const z1 = opts.zoomEnd ?? 1.14;
    const scale = PK.lerp(z0, z1, u).toFixed(4);
    const tx = PK.lerp(opts.panXStart ?? 0, opts.panXEnd ?? -14, u).toFixed(1);
    const ty = PK.lerp(opts.panYStart ?? 0, opts.panYEnd ?? -8, u).toFixed(1);
    const height = opts.height || 480;
    const radius = opts.radius ?? 24;
    const border = opts.border || "2.5px solid #262D3D";

    return `
      <div style="position:relative;width:100%;height:${height}px;border-radius:${radius}px;overflow:hidden;border:${border};box-shadow:0 24px 60px rgba(0,0,0,0.6);background:#0B0D10;">
        <img src="${PK.esc(src)}" style="width:100%;height:100%;object-fit:cover;transform:scale(${scale}) translate(${tx}px, ${ty}px);transform-origin:center center;" />
        <div style="position:absolute;inset:0;background:linear-gradient(180deg, rgba(11,13,16,0.18) 0%, rgba(11,13,16,0.72) 100%);"></div>
        ${opts.overlayHTML || ""}
      </div>
    `;
  };

  /**
   * Smooth slide/spring entrance CSS string for cards.
   */
  PK.slideStyle = (localT, opts = {}) => {
    const enterDur = opts.enterDur ?? 0.42;
    const u = PK.outCubic(PK.prog(localT, opts.delay ?? 0, enterDur));
    const dx = ((1 - u) * (opts.fromX ?? 0)).toFixed(1);
    const dy = ((1 - u) * (opts.fromY ?? 36)).toFixed(1);
    const sc = PK.lerp(opts.fromScale ?? 0.96, 1.0, u).toFixed(3);
    return `transform:translate(${dx}px, ${dy}px) scale(${sc});opacity:${u.toFixed(3)};`;
  };

  /**
   * Animated SVG Donut / Ring Chart (single focal number, zero clutter).
   */
  PK.donutChartSVG = (pct, localT, opts = {}) => {
    const size = opts.size || 280;
    const stroke = opts.stroke || 26;
    const color = opts.color || "#22C55E";
    const track = opts.track || "#1E293B";
    const r = (size - stroke) / 2;
    const c = 2 * Math.PI * r;
    const u = PK.outCubic(PK.prog(localT, opts.delay ?? 0.15, opts.dur ?? 1.1));
    const curPct = PK.clamp(pct * u, 0, 100);
    const dashOffset = (c * (1 - curPct / 100)).toFixed(2);
    const centerText = opts.centerText || `${Math.round(curPct)}%`;
    const subText = opts.subText || "";

    return `
      <svg width="${size}" height="${size}" viewBox="0 0 ${size} ${size}" style="display:block;margin:0 auto;">
        <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${track}" stroke-width="${stroke}" />
        <circle cx="${size / 2}" cy="${size / 2}" r="${r}" fill="none" stroke="${color}" stroke-width="${stroke}"
                stroke-linecap="round" stroke-dasharray="${c.toFixed(2)}" stroke-dashoffset="${dashOffset}"
                transform="rotate(-90 ${size / 2} ${size / 2})" />
        <text x="50%" y="${subText ? "47%" : "52%"}" text-anchor="middle" dominant-baseline="middle"
              fill="#F8FAFC" font-size="${opts.fontSize || 52}" font-weight="900" font-family="monospace">${PK.esc(centerText)}</text>
        ${subText ? `<text x="50%" y="65%" text-anchor="middle" dominant-baseline="middle" fill="#94A3B8" font-size="18" font-weight="800">${PK.esc(subText)}</text>` : ""}
      </svg>
    `;
  };

  /**
   * Animated SVG Trend Line Chart with glowing leading dot.
   */
  PK.lineChartSVG = (values, localT, opts = {}) => {
    const w = opts.width || 640;
    const h = opts.height || 220;
    const pad = 24;
    const color = opts.color || "#22C55E";
    const u = PK.outCubic(PK.prog(localT, opts.delay ?? 0.15, opts.dur ?? 1.4));
    const minV = Math.min(...values);
    const maxV = Math.max(...values);
    const span = Math.max(1e-6, maxV - minV);

    const pts = values.map((v, idx) => {
      const x = pad + (idx / Math.max(1, values.length - 1)) * (w - pad * 2);
      const y = h - pad - ((v - minV) / span) * (h - pad * 2);
      return { x, y };
    });

    const d = pts.map((p, i) => `${i === 0 ? "M" : "L"} ${p.x.toFixed(1)} ${p.y.toFixed(1)}`).join(" ");
    const totalLen = 1200;
    const offset = (totalLen * (1 - u)).toFixed(1);
    const headIdx = Math.min(pts.length - 1, Math.floor(u * (pts.length - 1)));
    const head = pts[headIdx];

    return `
      <svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" style="display:block;margin:0 auto;">
        <line x1="${pad}" y1="${h - pad}" x2="${w - pad}" y2="${h - pad}" stroke="#334155" stroke-width="2" />
        <path d="${d}" fill="none" stroke="${color}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"
              stroke-dasharray="${totalLen}" stroke-dashoffset="${offset}" />
        <circle cx="${head.x.toFixed(1)}" cy="${head.y.toFixed(1)}" r="10" fill="#F59E0B" opacity="${u > 0.05 ? 1 : 0}" />
      </svg>
    `;
  };

  global.PK = PK;
})(window);
