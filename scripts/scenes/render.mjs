// Renders the README bands with the 3D models from the portfolio repository. Needs Chrome.
// npm install, then: node render.mjs <portfolio folder> <output folder> [--still] [--scale=1.7] [band ...]
import { build } from "esbuild";
import { chromium } from "playwright-core";
import { mkdirSync, readFileSync, readdirSync, writeFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
const here = dirname(fileURLToPath(import.meta.url)), args = process.argv.slice(2), plain = args.filter(a => !a.startsWith("--"));
const [portfolio, out, ...only] = plain, stillOnly = args.includes("--still"), scale = Number(args.find(a => a.startsWith("--scale="))?.slice(8) ?? 1.7);
const names = only.length ? only : ["hero", "orbit-edge-x", "nyc-taxi-insight-agent", "sciverify", "globeradio", "more", "about", "contact"];
const { outputFiles: [bundle] } = await build({ entryPoints: [join(here, "scene.ts")], bundle: true, write: false, format: "iife", target: "es2022", alias: { "@portfolio": resolve(portfolio), three: resolve(portfolio, "node_modules/three") } });
const font = join(here, "node_modules/@fontsource-variable/archivo/files/archivo-latin-wdth-normal.woff2");
const html = `<style>@font-face{font-family:Archivo;font-weight:100 900;font-stretch:62% 125%;src:url(data:font/woff2;base64,${readFileSync(font, "base64")})}body{margin:0}</style><body></body>`;
const browser = await chromium.launch({ channel: "chrome", args: ["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"] });
const jobs = names.flatMap(name => [[name, false], [name, true]]);
async function worker() {
  for (let job; (job = jobs.shift());) {
    const [name, narrow] = job, label = name + (narrow ? "-narrow" : ""), page = await browser.newPage();
    page.on("pageerror", error => console.error(label, error.message));
    await page.setContent(html);
    await page.addScriptTag({ content: bundle.text });
    const started = Date.now(), info = await page.evaluate(([a, b, c]) => openBand(a, b, c), [name, narrow, scale]);
    const folder = join(out, label);
    mkdirSync(folder, { recursive: true });
    const save = async (i, still, file) => writeFileSync(join(folder, file), Buffer.from(await page.evaluate(([a, b]) => band.frame(a, b), [i, still]), "base64"));
    await save(Math.round(info.count * .4), true, "still.png");
    if (!stillOnly) {
      await page.evaluate(([a, b, c]) => openBand(a, b, c), [name, narrow, scale]);
      for (let i = 0; i < info.count; i++) await save(i, false, String(i).padStart(4, "0") + ".png");
    }
    console.log(label, info.width + "x" + info.height, info.count + " frames", "text ends", info.textEnd, ((Date.now() - started) / 1000).toFixed(1) + "s");
    await page.close();
  }
}
await Promise.all([worker(), worker(), worker(), worker()]);
await browser.close();
