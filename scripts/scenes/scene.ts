// Draws one band of the README at a time, using the models from the portfolio.
import * as THREE from "three";
import { CROSSBAR, DOTS, LINE, NAME_END, STEP } from "@portfolio/app/world/path";
import { BUILDERS } from "@portfolio/app/world/props";
import { createRobot } from "@portfolio/app/world/robot";
import { signals } from "@portfolio/app/world/signals";
import { BANDS, type Band } from "./bands";

const INK = "#17181c", PITCH = .8, SIN = Math.sin(PITCH), COS = Math.cos(PITCH), FPS = 20;
type P = [number, number];
const clamp = THREE.MathUtils.clamp, smooth = THREE.MathUtils.smoothstep;

/** Straight runs joined by round corners, sampled every 2 px. */
function track(points: P[], radius: number): P[] {
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  let d = `M${points[0]}`;
  for (let i = 1; i < points.length - 1; i++) {
    const [a, b, c] = [points[i - 1], points[i], points[i + 1]];
    const cut = (p: P): P => { const l = Math.hypot(p[0] - b[0], p[1] - b[1]), r = Math.min(radius, l / 2) / l; return [b[0] + (p[0] - b[0]) * r, b[1] + (p[1] - b[1]) * r]; };
    d += `L${cut(a)}Q${b} ${cut(c)}`;
  }
  path.setAttribute("d", d + `L${points.at(-1)}`);
  return sample(path);
}
function sample(path: SVGPathElement): P[] {
  const n = Math.ceil(path.getTotalLength() / 2);
  return Array.from({ length: n + 1 }, (_, i) => { const p = path.getPointAtLength(path.getTotalLength() * i / n); return [p.x, p.y]; });
}

export async function open(id: string, narrow: boolean, scale: number) {
  const band: Band = BANDS[id], W = narrow ? 640 : 1000, H = (narrow ? band.tall : band.height), hero = id === "hero";
  const size = narrow ? 58 : 92, k = size / 3.5, tapeWidth = narrow ? 12 : 17;
  const gl = document.createElement("canvas"), out = document.createElement("canvas");
  out.width = Math.round(W * scale); out.height = Math.round(H * scale);
  document.body.replaceChildren(out);
  const renderer = new THREE.WebGLRenderer({ canvas: gl, alpha: true, antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1);
  // Drawn at twice the size, then scaled down for clean edges.
  renderer.setSize(out.width * 1.5, out.height * 1.5, false);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene(), w = W / k, h = H / k;
  const camera = new THREE.OrthographicCamera(-w / 2, w / 2, h / 2, -h / 2, 1, 300);
  const world = (x: number, y: number) => new THREE.Vector3(x / k, 0, y / k / SIN);
  const middle = world(W / 2, H / 2);
  camera.position.set(middle.x, Math.sin(PITCH) * 120, middle.z + Math.cos(PITCH) * 120);
  camera.lookAt(middle);
  scene.add(new THREE.HemisphereLight("#ffffff", "#d9cfe6", 2.1));
  const sun = new THREE.DirectionalLight("#fff6e6", 2.3), lens = sun.shadow.camera;
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.normalBias = .04;
  sun.shadow.radius = 3;
  lens.left = lens.bottom = -30; lens.right = lens.top = 30; lens.far = 130;
  sun.position.set(middle.x - 20, 44, middle.z + 14);
  sun.target.position.copy(middle);
  scene.add(sun, sun.target);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(300, 300), new THREE.ShadowMaterial({ color: "#1c1a3a", opacity: .24 }));
  floor.rotation.x = -Math.PI / 2;
  floor.receiveShadow = true;
  scene.add(floor);

  // The line, in pixels.
  let line: P[], writeEnd = 0;
  const side = band.side === "right";
  const edge = narrow ? 50 : 70, enter = side ? W - edge : edge, leave = W - enter;
  const letter = ({ x, z }: { x: number; z: number }): P => [(narrow ? 38 : 50) + (x + 15.4) * k, (narrow ? 172 : 262) + (z - 1.575) * k];
  if (hero) {
    const name = LINE.slice(0, Math.round(NAME_END / STEP) + 1).map(letter), [ex, ey] = name.at(-1)!, [sx, sy] = name[0];
    const intro = Array.from({ length: 40 }, (_, i): P => [-60 + (sx + 60) * i / 40, sy]);
    const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
    const ox = W - edge, r = narrow ? 44 : 70;
    path.setAttribute("d", `M${ex} ${ey}C${ex + r * .5} ${ey} ${ox} ${ey} ${ox} ${ey + r}V${H + 60}`);
    const tail = sample(path);
    line = [...intro, ...name, ...tail];
    writeEnd = intro.length + name.length + Math.round(tail.length * (narrow ? .3 : .34));
  } else if (id === "contact") line = track([[enter, -30], [enter, H - (narrow ? 62 : 76)], [W * (narrow ? .74 : .8), H - (narrow ? 62 : 76)]], narrow ? 55 : 80);
  else line = track([[enter, -30], [enter, H - (narrow ? 70 : 78)], [leave, H - (narrow ? 70 : 78)], [leave, H + 30]], narrow ? 52 : 80);
  const along = [0];
  for (let i = 1; i < line.length; i++) along.push(along[i - 1] + Math.hypot(line[i][0] - line[i - 1][0], line[i][1] - line[i - 1][1]));

  const ink = new THREE.MeshBasicMaterial({ color: INK, side: THREE.DoubleSide });
  const ribbon = (points: P[], y: number) => {
    const position: number[] = [], index: number[] = [];
    points.forEach((p, i) => {
      const a = points[Math.max(0, i - 2)], b = points[Math.min(points.length - 1, i + 2)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      const nx = -(b[1] - a[1]) / l * tapeWidth / 2, ny = (b[0] - a[0]) / l * tapeWidth / 2;
      const q = world(p[0] + nx, p[1] + ny), r = world(p[0] - nx, p[1] - ny);
      position.push(q.x, y, q.z, r.x, y, r.z);
      if (i) { const o = i * 2; index.push(o - 2, o, o - 1, o - 1, o, o + 1); }
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
    geometry.setIndex(index);
    const part = new THREE.Mesh(geometry, ink);
    part.frustumCulled = false;
    scene.add(part);
    return part;
  };
  const tape = ribbon(line, .015);
  const disc = ([x, y]: P, r: number) => {
    const dot = new THREE.Mesh(new THREE.CircleGeometry(1, 40), ink), at = world(x, y);
    dot.rotation.x = -Math.PI / 2;
    dot.position.set(at.x, .03, at.z);
    dot.userData.size = r / k;
    dot.scale.set(r / k, r / k / SIN, 1);
    scene.add(dot);
    return dot;
  };
  const near = (p: P) => { let best = 0, d = 1e9; line.forEach((q, i) => { const e = Math.hypot(q[0] - p[0], q[1] - p[1]); if (e < d) { d = e; best = i; } }); return best; };
  const marks: { part: THREE.Mesh; at: number; dot: boolean }[] = [];
  if (hero) {
    for (const p of DOTS.map(letter)) marks.push({ part: disc(p, tapeWidth * .8), at: near([p[0], p[1] + size * .55]) + 14, dot: true });
    marks.push({ part: ribbon(CROSSBAR.map(letter), .03), at: near(letter({ x: 11.2, z: 1.4 })), dot: false });
  }
  if (id === "contact") disc(line.at(-1)!, tapeWidth / 2);

  let robot: ReturnType<typeof createRobot> | undefined, travelled = 0;
  const heading = (i: number) => {
    const a = line[clamp(i - 8, 0, line.length - 1)], b = line[clamp(i + 8, 0, line.length - 1)], p = world(...a), q = world(...b);
    return Math.atan2(q.x - p.x, q.z - p.z);
  };
  const put = (i: number) => {
    const n = clamp(Math.round(i), 0, line.length - 1), at = world(...line[n]);
    robot!.robot.position.set(at.x, 0, at.z);
    robot!.robot.rotation.y = heading(n);
    robot!.spin((along[n] - travelled) / k);
    travelled = along[n];
  };
  if (hero || id === "contact") {
    robot = createRobot(scene);
    robot.robot.scale.setScalar(narrow ? 1.5 : 1.32);
    robot.sense(false, false);
    if (id === "contact") put(line.length * (narrow ? .8 : .86));
  }

  // The model, sized to fill its space.
  let tick: ((t: number, dt: number) => void) | undefined, model: THREE.Group | undefined;
  if (band.model) {
    const holder = new THREE.Group();
    model = new THREE.Group();
    holder.add(model);
    scene.add(holder);
    tick = BUILDERS[band.model](model);
    model.rotation.y = band.turn ?? 0;
    band.setup?.(model);
    for (let i = 0; i < 60; i++) tick(0, .05);
    model.updateMatrixWorld(true);
    let [x0, x1, y0, y1] = [1e9, -1e9, 1e9, -1e9];
    const v = new THREE.Vector3();
    model.traverse(part => {
      if (!(part instanceof THREE.Mesh) || (part.material as THREE.Material).transparent) return;
      const position = part.geometry.getAttribute("position");
      for (let i = 0; i < position.count; i += 3) {
        v.fromBufferAttribute(position, i).applyMatrix4(part.matrixWorld);
        const y = v.z * SIN - v.y * COS;
        x0 = Math.min(x0, v.x); x1 = Math.max(x1, v.x); y0 = Math.min(y0, y); y1 = Math.max(y1, y);
      }
    });
    const [bx, by, bw, bh] = narrow ? band.boxTall : band.box, fit = Math.min(bw / (x1 - x0), bh / (y1 - y0)) / k;
    holder.scale.setScalar(fit);
    const at = world(bx + bw / 2 - (x0 + x1) / 2 * fit * k, by + bh / 2 - (y0 + y1) / 2 * fit * k);
    holder.position.copy(at);
  }

  // Lettering sits on its own layer, set once.
  await Promise.all(["800 60px Archivo", "500 24px Archivo", "650 24px Archivo"].map(font => document.fonts.load(font)));
  const words = document.createElement("canvas");
  words.width = out.width; words.height = out.height;
  const ctx = words.getContext("2d")!;
  ctx.scale(scale, scale);
  ctx.fillStyle = INK;
  const wrap = (text: string, max: number) => {
    const rows = [""];
    for (const word of text.split(" ")) {
      const longer = (rows.at(-1) + " " + word).trim();
      if (ctx.measureText(longer).width > max && rows.at(-1)) rows.push(word); else rows[rows.length - 1] = longer;
    }
    return rows;
  };
  const type = (font: string, spacing: string, stretch: CanvasFontStretch) => { ctx.font = font; ctx.letterSpacing = spacing; ctx.fontStretch = stretch; };
  const [tx, ty, tw] = narrow ? band.textTall : band.text;
  let y = ty;
  const title = narrow ? band.titleTall ?? 56 : band.titleSize ?? 62;
  type(`800 ${title}px Archivo`, `${-title * .035}px`, "semi-expanded");
  for (const row of band.title.split("\n").flatMap(part => wrap(part, tw))) { y += title * .98; ctx.fillText(row, tx, y); }
  const body = narrow ? 30 : 25;
  type(`500 ${body}px Archivo`, "0px", "normal");
  y += body * .55;
  const lines = wrap(band.body, tw);
  for (const row of lines) { y += body * 1.34; ctx.fillText(row, tx, y); }
  if (band.note) {
    y += body * .5;
    const note = narrow ? 25 : 20.5;
    type(`500 ${note}px Archivo`, "0px", "normal");
    ctx.globalAlpha = .78;
    for (const row of wrap(band.note, tw)) { y += note * 1.36; ctx.fillText(row, tx, y); }
    ctx.globalAlpha = 1;
  }
  if (band.action) {
    const big = narrow ? 28 : 23;
    type(`650 ${big}px Archivo`, "0px", "normal");
    const pad = big, tall = big * 2.05, wide = ctx.measureText(band.action).width + pad * 2;
    y += big * .95;
    ctx.beginPath(); ctx.roundRect(tx, y, wide, tall, tall / 2); ctx.fill();
    ctx.fillStyle = "#fff";
    ctx.fillText(band.action, tx + pad, y + tall / 2 + big * .35);
    y += tall;
  }

  const paper = out.getContext("2d")!;
  function compose() {
    renderer.render(scene, camera);
    paper.fillStyle = band.ground;
    paper.globalCompositeOperation = "source-over";
    paper.fillRect(0, 0, out.width, out.height);
    paper.imageSmoothingQuality = "high";
    paper.drawImage(gl, 0, 0, out.width, out.height);
    paper.drawImage(words, 0, 0);
    if (hero) { // Round the top of the strip.
      const r = 22 * scale;
      paper.globalCompositeOperation = "destination-in";
      paper.beginPath(); paper.roundRect(0, 0, out.width, out.height + r, r); paper.fill();
    } else if (id === "contact") {
      const r = 22 * scale;
      paper.globalCompositeOperation = "destination-in";
      paper.beginPath(); paper.roundRect(0, -r, out.width, out.height + r, r); paper.fill();
    }
  }

  // Hero timing: write, rest, leave with the tape lifting behind.
  const W0 = 5.6, REST = 4.2, OUT = 1.5, end = line.length - 1;
  function heroAt(t: number) {
    const total = along.at(-1)!, stop = along[writeEnd];
    const find = (d: number) => { let lo = 0, hi = end; while (lo < hi) { const m = (lo + hi) >> 1; if (along[m] < d) lo = m + 1; else hi = m; } return lo; };
    let head: number, tail = 0, tip: number;
    if (t < W0) { const u = t / W0; head = find(stop * (u < .9 ? u * 1.053 : 1 - (1 - u) ** 2 * 5.23)); tip = head; }
    else if (t < W0 + REST) { head = writeEnd; tip = find(stop + (t - W0) * 1500); }
    else { const u = (t - W0 - REST) / OUT; head = find(stop + (total - stop) * u * u * 1.6); tip = end; tail = find(total * smooth(u, .1, 1)); }
    put(head);
    tape.geometry.setDrawRange(tail * 6, Math.max(0, tip - tail) * 6);
    for (const { part, at, dot } of marks) {
      const age = (tip - at) / 30, shown = tip > at && tail < at;
      part.visible = shown;
      if (dot && shown) { const s = part.userData.size * (age < 1 ? .4 + age * .85 : age < 2 ? 1.25 - (age - 1) * .25 : 1); part.scale.set(s, s / SIN, 1); }
    }
  }

  const seconds = hero ? W0 + REST + OUT + .4 : band.seconds, count = Math.round(seconds * FPS);
  // One silent lap first, so eased parts end where they began.
  if (!hero) for (let i = 0; i < count; i++) { band.play?.(i / FPS, signals, model!); tick?.(band.time ? band.time(i / FPS) : i / FPS, 1 / FPS); band.after?.(i / FPS, model!); }
  return {
    count, width: out.width, height: out.height, textEnd: Math.round(y),
    async frame(i: number, still = false) {
      const t = i / FPS;
      if (hero) heroAt(still ? W0 + 2 : t);
      else { band.play?.(t, signals, model!); tick?.(band.time ? band.time(t) : t, 1 / FPS); band.after?.(t, model!); }
      compose();
      const blob = await new Promise<Blob>(done => out.toBlob(b => done(b!), "image/png"));
      const bytes = new Uint8Array(await blob.arrayBuffer());
      let text = "";
      for (let n = 0; n < bytes.length; n += 32768) text += String.fromCharCode(...bytes.subarray(n, n + 32768));
      return btoa(text);
    },
  };
}
(globalThis as any).openBand = async (id: string, narrow: boolean, scale: number) => {
  const band = await open(id, narrow, scale);
  (globalThis as any).band = band;
  return { count: band.count, width: band.width, height: band.height, textEnd: band.textEnd };
};
