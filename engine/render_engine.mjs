#!/usr/bin/env node
/**
 * Rupee Explainer Studio — Deterministic HTML5 / CSS / SVG -> FFmpeg Render Engine
 *
 * Usage:
 *   1. Export lossless PNG scene previews + Blueprint Thumbnail (fast visual QA):
 *      node engine/render_engine.mjs --episode ./my_episode/episode.html --out ./my_episode --previews 0.4,3.2,7.5 --thumb
 *
 *   2. Render full 1920x1080 MP4 across parallel Chromium worker tabs -> FFmpeg:
 *      node engine/render_engine.mjs --episode ./my_episode/episode.html --out ./my_episode/final_video.mp4 --duration 12.0 --fps 30 --audio ./my_episode/mixed_audio.wav
 */

import { spawn } from "node:child_process";
import { existsSync, mkdirSync, writeFileSync } from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { chromium } from "playwright-core";

const CHROME_CANDIDATES = [
  process.env.CHROME_PATH,
  process.env.PUPPETEER_EXECUTABLE_PATH,
  process.env.FLOW_MCP_CHROME,
  "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe",
  "C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe",
  process.env.LOCALAPPDATA ? path.join(process.env.LOCALAPPDATA, "Google\\Chrome\\Application\\chrome.exe") : null,
  "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
  "C:\\Program Files\\Microsoft\\Edge\\Application\\msedge.exe",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
  "/snap/bin/chromium",
  "/usr/bin/microsoft-edge",
].filter(Boolean);

function findBrowserExecutable() {
  const found = CHROME_CANDIDATES.find((p) => existsSync(p));
  if (!found) {
    throw new Error("Could not find Chrome, Chromium, or Edge executable. Set CHROME_PATH environment variable.");
  }
  return found;
}

function parseArgs(argv) {
  const args = {
    episode: "",
    out: "",
    duration: 0,
    fps: 30,
    width: 1920,
    height: 1080,
    workers: Math.min(8, Math.max(4, os.cpus().length - 1)),
    audio: "",
    previews: "",
    thumb: false,
    jpegQuality: 96,
    crf: 17,
  };
  for (let i = 2; i < argv.length; i++) {
    const k = argv[i];
    const v = argv[i + 1];
    if (k === "--episode") { args.episode = v; i++; }
    else if (k === "--out") { args.out = v; i++; }
    else if (k === "--duration") { args.duration = Number(v); i++; }
    else if (k === "--fps") { args.fps = Number(v); i++; }
    else if (k === "--width") { args.width = Number(v); i++; }
    else if (k === "--height") { args.height = Number(v); i++; }
    else if (k === "--workers") { args.workers = Number(v); i++; }
    else if (k === "--audio") { args.audio = v; i++; }
    else if (k === "--previews") { args.previews = v; i++; }
    else if (k === "--thumb") { args.thumb = true; }
    else if (k === "--crf") { args.crf = Number(v); i++; }
  }
  if (!args.episode) {
    throw new Error("Missing required --episode <path/to/episode.html>");
  }
  return args;
}

async function openWorkerPage(browser, episodeUrl, width, height) {
  const context = await browser.newContext({
    viewport: { width, height },
    deviceScaleFactor: 1,
  });
  const page = await context.newPage();
  page.on("pageerror", (err) => {
    console.error("[Episode Page Error]", err.message);
  });
  await page.goto(episodeUrl, { waitUntil: "load", timeout: 30000 });
  await page.evaluate(() => (document.fonts ? document.fonts.ready : Promise.resolve()));
  return { context, page };
}

async function main() {
  const args = parseArgs(process.argv);
  const episodeAbs = path.resolve(args.episode);
  if (!existsSync(episodeAbs)) {
    throw new Error(`Episode HTML not found: ${episodeAbs}`);
  }
  const episodeUrl = pathToFileURL(episodeAbs).href;
  const executablePath = findBrowserExecutable();

  const browser = await chromium.launch({
    executablePath,
    headless: true,
    args: [
      "--disable-gpu-vsync",
      "--hide-scrollbars",
      "--mute-audio",
      "--no-first-run",
      "--no-default-browser-check",
      "--allow-file-access-from-files",
    ],
  });

  try {
    // 1. Fast Preview & Blueprint Thumbnail Mode
    if (args.previews || args.thumb) {
      const outDir = path.resolve(args.out || path.dirname(episodeAbs));
      const previewDir = path.join(outDir, "previews");
      mkdirSync(previewDir, { recursive: true });

      const { page } = await openWorkerPage(browser, episodeUrl, args.width, args.height);

      if (args.thumb) {
        const hasThumb = await page.evaluate(() => typeof window.renderThumbnail === "function");
        if (hasThumb) {
          await page.evaluate(() => window.renderThumbnail());
          const thumbPath = path.join(outDir, "thumbnail.png");
          const buf = await page.screenshot({ type: "png" });
          writeFileSync(thumbPath, buf);
          console.log(`Saved Blueprint Thumbnail -> ${thumbPath}`);
        }
      }

      if (args.previews) {
        const times = args.previews === "auto"
          ? await page.evaluate(() => window.EPISODE_PREVIEW_TIMES || [0.3, 2.5, 5.0])
          : args.previews.split(",").map((s) => Number(s.trim())).filter((n) => !Number.isNaN(n));

        for (let idx = 0; idx < times.length; idx++) {
          const t = times[idx];
          await page.evaluate((timeSec) => window.renderAt(timeSec), t);
          const fname = `preview_${String(idx + 1).padStart(2, "0")}_${t.toFixed(2)}s.png`;
          const fpath = path.join(previewDir, fname);
          const buf = await page.screenshot({ type: "png" });
          writeFileSync(fpath, buf);
          console.log(`Saved preview [${idx + 1}/${times.length}] t=${t.toFixed(2)}s -> ${fpath}`);
        }
      }

      if (!args.duration) {
        return;
      }
    }

    // 2. Full Parallel Deterministic Video Render -> FFmpeg
    const probeWorker = await openWorkerPage(browser, episodeUrl, args.width, args.height);
    const epDuration = args.duration || (await probeWorker.page.evaluate(() => Number(window.EPISODE_DURATION || 10)));
    await probeWorker.context.close();

    const totalFrames = Math.max(1, Math.round(epDuration * args.fps));
    const outMp4 = path.resolve(args.out || path.join(path.dirname(episodeAbs), "output.mp4"));
    mkdirSync(path.dirname(outMp4), { recursive: true });

    const workerCount = Math.min(args.workers, totalFrames);
    console.log(
      `Rendering ${totalFrames} frames (${epDuration.toFixed(2)}s @ ${args.fps}fps, ${args.width}x${args.height}) using ${workerCount} parallel Chromium tabs -> ${outMp4}`
    );

    const workers = await Promise.all(
      Array.from({ length: workerCount }, () => openWorkerPage(browser, episodeUrl, args.width, args.height))
    );

    const ffArgs = [
      "-y",
      "-hide_banner",
      "-loglevel", "error",
      "-f", "image2pipe",
      "-vcodec", "mjpeg",
      "-framerate", String(args.fps),
      "-i", "-",
    ];
    if (args.audio && existsSync(path.resolve(args.audio))) {
      ffArgs.push("-i", path.resolve(args.audio));
    }
    ffArgs.push(
      "-c:v", "libx264",
      "-profile:v", "high",
      "-preset", "medium",
      "-crf", String(args.crf),
      "-pix_fmt", "yuv420p",
    );
    if (args.audio && existsSync(path.resolve(args.audio))) {
      ffArgs.push("-c:a", "aac", "-b:a", "192k", "-shortest");
    }
    ffArgs.push("-movflags", "+faststart", outMp4);

    const ff = spawn("ffmpeg", ffArgs, { stdio: ["pipe", "inherit", "inherit"] });
    const ffDone = new Promise((resolve, reject) => {
      ff.on("error", reject);
      ff.on("close", (code) => {
        if (code === 0) resolve();
        else reject(new Error(`FFmpeg exited with code ${code}`));
      });
    });

    const writeBuffer = (buf) =>
      new Promise((resolve, reject) => {
        const ok = ff.stdin.write(buf, (err) => {
          if (err) reject(err);
        });
        if (ok) resolve();
        else ff.stdin.once("drain", resolve);
      });

    const tStart = Date.now();
    const batchSize = workerCount * 3;

    for (let base = 0; base < totalFrames; base += batchSize) {
      const count = Math.min(batchSize, totalFrames - base);
      const batchBuffers = new Array(count);

      await Promise.all(
        workers.map(async (w, wIdx) => {
          for (let offset = wIdx; offset < count; offset += workerCount) {
            const frameIdx = base + offset;
            const tSec = frameIdx / args.fps;
            await w.page.evaluate((t) => window.renderAt(t), tSec);
            batchBuffers[offset] = await w.page.screenshot({
              type: "jpeg",
              quality: args.jpegQuality,
              optimizeForSpeed: true,
            });
          }
        })
      );

      for (let i = 0; i < count; i++) {
        await writeBuffer(batchBuffers[i]);
      }

      const doneFrames = base + count;
      if (doneFrames % (batchSize * 4) === 0 || doneFrames === totalFrames) {
        const elapsed = (Date.now() - tStart) / 1000;
        const speedFps = doneFrames / Math.max(0.01, elapsed);
        console.log(
          `  [${((doneFrames / totalFrames) * 100).toFixed(1)}%] ${doneFrames}/${totalFrames} frames | ${speedFps.toFixed(1)} fps`
        );
      }
    }

    ff.stdin.end();
    await ffDone;
    await Promise.all(workers.map((w) => w.context.close()));

    const totalSec = ((Date.now() - tStart) / 1000).toFixed(2);
    console.log(`Render complete in ${totalSec}s -> ${outMp4}`);
  } finally {
    await browser.close();
  }
}

main().catch((err) => {
  console.error("FATAL:", err);
  process.exit(1);
});
