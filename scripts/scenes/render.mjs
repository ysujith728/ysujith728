// node render.mjs <output folder> [--still] [--scale=1.6] [panel ...]   Needs Chrome.
import { chromium } from "playwright-core"; import { feature } from "topojson-client";
import { mkdirSync, readFileSync, writeFileSync, readdirSync } from "node:fs"; import { join, dirname } from "node:path"; import { fileURLToPath } from "node:url"; import { createRequire } from "node:module";
import { PANELS, BODIES, WORDS, SUN, top, orbitRadii, toolArcs, toolRows } from "./plan.mjs";
const here = dirname(fileURLToPath(import.meta.url)), need = createRequire(import.meta.url), args = process.argv.slice(2), [out, ...only] = args.filter(a => !a.startsWith("--"));
const still = args.includes("--still"), scale = Number(args.find(a => a.startsWith("--scale="))?.slice(8) ?? 1.6), FPS = 12, SECONDS = { hero: 7, tools: 7 };
const world = JSON.parse(readFileSync(need.resolve("world-atlas/land-50m.json"), "utf8")), land = feature(world, world.objects.land).features.flatMap(f => f.geometry.type === "Polygon" ? [f.geometry.coordinates] : f.geometry.coordinates);
const font = readFileSync(need.resolve("@fontsource-variable/jost/files/jost-latin-wght-normal.woff2"), "base64"), glsl = readFileSync(join(here, "space.glsl"), "utf8"), js = readFileSync(join(here, "page.js"), "utf8");
const icons = Object.fromEntries(readdirSync(join(here, "icons")).map(f => [f.slice(0, -4), "data:image/svg+xml;base64," + readFileSync(join(here, "icons", f), "base64")]));
const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"] });
const jobs = PANELS.filter(p => p.kind !== undefined && (!only.length || only.includes(p.id))).flatMap(p => ["wide", "narrow"].map(mode => [p, mode]));
async function work() { for (let job; (job = jobs.shift());) {
  const [p, mode] = job, page = await browser.newPage(), W = mode === "wide" ? 1000 : 640, seconds = SECONDS[p.id] ?? 8, folder = join(out, p.id + (mode === "narrow" ? "-narrow" : "")), rows = toolRows(mode);
  page.on("pageerror", e => console.error(p.id, e.message)); await page.setContent(`<style>@font-face{font-family:Jost;font-weight:100 900;src:url(data:font/woff2;base64,${font})}</style>`); await page.addScriptTag({ content: js });
  const used = p.id === "tools" ? icons : {};
  await page.evaluate(a => start(a), { id: p.id, mode, scale, glsl, land: p.id === "globeradio" ? land : [], icons: used, plan: { W, H: p[mode], top: top(p.id, mode), sun: SUN[mode], bodies: BODIES[p.id][mode], kind: p.kind, orbits: orbitRadii(mode), arcs: p.id === "tools" ? toolArcs(mode) : [], rows, words: WORDS[p.id], fade: [p.id === "contact" ? 130 : 0, p.id === "tools" ? 200 : 0] } });
  mkdirSync(folder, { recursive: true }); const n = Math.round(seconds * FPS), started = Date.now(), save = async (t, f) => writeFileSync(join(folder, f), Buffer.from(await page.evaluate(t => shot(t), t), "base64"));
  await save(.79, "still.png"); if (!still) for (let i = 0; i < n; i++) await save(i / n, String(i).padStart(4, "0") + ".png");
  console.log(folder.split(/[\\/]/).pop(), n, "frames, text ends", Math.round(await page.evaluate(() => textEnd)), "of", p[mode], ((Date.now() - started) / 1000).toFixed(1) + "s"); await page.close();
} }
await Promise.all([work(), work(), work()]); await browser.close();
