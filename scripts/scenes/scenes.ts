// The 3D stages. Each returns an update(seconds) and, if it has labels, a draw() for the flat layer on top.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { spectrum, type Mode } from "./plan";

export const BACK = "#0a0c13";
export const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const ease = (a: number, b: number, v: number) => { const k = clamp((v - a) / (b - a)); return k * k * (3 - 2 * k); };
const swift = (k: number) => k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2;
const mix = THREE.MathUtils.lerp;
export function random(seed: number) { return () => (seed = (seed * 16807) % 2147483647) / 2147483647; }
type Flat = { c: CanvasRenderingContext2D; at(v: THREE.Vector3): [number, number]; mode: Mode; W: number; H: number };
export interface Stage { scene: THREE.Scene; camera: THREE.PerspectiveCamera; seconds: number; update(t: number): void; draw?(f: Flat, t: number): void; caption?(t: number): string; bloom?: number }

const gloss = (color: string, more: THREE.MeshPhysicalMaterialParameters = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: .3, clearcoat: 1, clearcoatRoughness: .18, ...more });
function world(fov: number, from: [number, number, number], to: [number, number, number], aspect: number) {
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(fov, aspect, .1, 200);
  scene.background = new THREE.Color(BACK); camera.position.set(...from); camera.lookAt(...to);
  const key = new THREE.DirectionalLight("#fff4e6", 1.9), rim = new THREE.DirectionalLight("#7aa2ff", 1.5);
  key.position.set(-6, 12, 9); rim.position.set(8, 5, -9); key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 6; key.shadow.normalBias = .03;
  Object.assign(key.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11, far: 40 }); scene.add(key, rim, new THREE.AmbientLight("#8fa4ff", .25));
  return { scene, camera };
}
/** A dark, slightly glossy floor: the mirrored copy below shows through it. */
function floor(scene: THREE.Scene, mirrored?: THREE.Object3D, clear = .8, fade = 9) {
  const size = 80, cloth = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.MeshBasicMaterial({ color: BACK, transparent: true, opacity: clear })); cloth.rotation.x = -Math.PI / 2; cloth.position.y = -.002; scene.add(cloth);
  const shade = new THREE.Mesh(new THREE.PlaneGeometry(size, size), new THREE.ShadowMaterial({ opacity: .5 })); shade.rotation.x = -Math.PI / 2; shade.receiveShadow = true; scene.add(shade);
  if (mirrored) { mirrored.scale.y = -1; scene.add(mirrored); }
}
const glowMaterial = (color: string, power = 2.2) => new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), transparent: true });
function label({ c, mode }: Flat, x: number, y: number, words: string, color: string, alpha = 1, size = mode === "narrow" ? 21 : 18, filled = false) {
  if (alpha <= .01) return; c.save(); c.globalAlpha = alpha; c.font = `500 ${size}px PlexSans`; const w = c.measureText(words).width + size * 1.5, h = size * 1.9; c.beginPath(); c.roundRect(x - w / 2, y - h / 2, w, h, h / 2); c.fillStyle = filled ? color : "rgba(14,17,27,.86)"; c.fill(); if (!filled) { c.strokeStyle = color; c.lineWidth = 1.5; c.stroke(); } c.fillStyle = filled ? "#0a0c13" : color; c.textAlign = "center"; c.fillText(words, x, y + size * .35); c.restore();
}

/** A real bottom-up merge sort puts the slices of the name back in order. */
function hero(mode: Mode, aspect: number): Stage {
  const narrow = mode === "narrow", N = 128, span = 12.8, tall = narrow ? 3.4 : 2.75, w = span / N, height = (v: number) => tall * (1.02 + .62 * v / (N - 1)), rnd = random(77);
  const { scene, camera } = world(24, [0, narrow ? 4.2 : 3.7, narrow ? 24.4 : 16.9], [0, narrow ? 2 : 1.62, 0], aspect); (camera as any).home = camera.position.clone();
  const order = Array.from({ length: N }, (_, i) => i); for (let i = N - 1; i; i--) { const j = Math.floor(rnd() * (i + 1)); [order[i], order[j]] = [order[j], order[i]]; }
  const passes = [order.slice()], fromLeft: boolean[][] = []; let compared = 0;
  for (let run = 1; run < N; run *= 2) { const a = passes.at(-1)!, out: number[] = [], side: boolean[] = []; for (let s = 0; s < N; s += run * 2) { let i = s, j = s + run; const m = s + run, e = Math.min(N, s + run * 2); while (i < m || j < e) { const left = j >= e || (i < m && (compared++, a[i] <= a[j])); side[left ? a[i] : a[j]] = left; out.push(left ? a[i++] : a[j++]); } } passes.push(out); fromLeft.push(side); }
  const place = passes.map(a => { const p: number[] = []; a.forEach((v, i) => { p[v] = i; }); return p; }), total = passes.length - 1;
  const sheet = document.createElement("canvas"); sheet.width = 2560; sheet.height = Math.round(2560 * tall / span); const c = sheet.getContext("2d")!; c.fillStyle = "#fff"; c.textAlign = "center"; const size = sheet.height * (narrow ? .94 : 1.02); c.font = `700 ${size}px PlexSans`; c.letterSpacing = size * .035 + "px"; c.fillText("Sujith", 1280 + size * .02, sheet.height * (narrow ? .735 : .75));
  const map = new THREE.CanvasTexture(sheet); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
  const build = () => { const g = new THREE.Group(), box = new RoundedBoxGeometry(w * .86, 1, .62, 1, .012); const bars = Array.from({ length: N }, (_, v) => {
    const bar = new THREE.Group(), body = new THREE.Mesh(box, gloss(spectrum(v / (N - 1)), { roughness: .42, clearcoat: .6 })); body.castShadow = true; body.scale.y = height(v); body.position.y = height(v) / 2; const face = new THREE.PlaneGeometry(w * .86, tall), uv = face.getAttribute("uv"); for (let i = 0; i < 4; i++) uv.setX(i, (v + (uv.getX(i) ? .93 : .07)) / N);
    const ink = new THREE.Mesh(face, new THREE.MeshBasicMaterial({ map, transparent: true, color: new THREE.Color(1, 1, 1) })); ink.position.set(0, tall / 2, .313); bar.add(body, ink); g.add(bar); return { bar, body }; }); return { g, bars }; };
  const top = build(), low = build(); for (const { bar } of low.bars) bar.children[1].visible = false; scene.add(top.g); floor(scene, low.g, .84);
  const START = .5, PASS = .5, END = START + PASS * total, OUT = 8.7;
  return { scene, camera, seconds: 10, bloom: .3, caption: t => t < START ? "Shuffled into 128 slices" : t < END ? `Merge sort, pass ${Math.min(total, Math.floor((t - START) / PASS) + 1)} of ${total}` : t < OUT ? `Sorted in ${total} passes and ${compared} comparisons` : "Shuffling again",
    update(t) {
      camera.position.x = -2.4; camera.lookAt(0, narrow ? 2 : 1.62, 0);
      for (let v = 0; v < N; v++) {
        let x: number, z = 0, y = 0, hot = 0;
        if (t < OUT) { const k = clamp((t - START) / PASS, 0, total), i = Math.min(total - 1, Math.floor(k)), a = place[i][v], b = place[i + 1][v], late = (v % 16) / 16 * .22, u = clamp((k - i - late) / .78), far = Math.min(1, Math.abs(b - a) / 6); x = mix(a, b, swift(u)); const arc = Math.sin(Math.PI * u) * far; z = arc * (fromLeft[i][v] ? -1.1 : 1.5); y = arc * (fromLeft[i][v] ? .1 : .5); hot = arc; }
        else { const late = v / N * .25, u = clamp((t - OUT - late) / .8), e = swift(u), arc = Math.sin(Math.PI * u); x = mix(v, place[0][v], e); z = arc * ((v * 7) % 5 - 1.5) * .9; y = arc * ((v * 3) % 4) * .35; hot = arc * .5; }
        for (const { bars } of [top, low]) { const { bar, body } = bars[v]; bar.position.set((x - (N - 1) / 2) * w, y, z); const m = body.material as THREE.MeshPhysicalMaterial; m.emissive.copy(m.color).multiplyScalar(.05 + hot * .55); }
      }
    } };
}

function laptop(screen: THREE.Material) {
  const g = new THREE.Group(), metal = gloss("#6d7794", { metalness: .35, roughness: .45, clearcoat: .3 }), dark = gloss("#171b28"); const base = new THREE.Mesh(new RoundedBoxGeometry(1.7, .09, 1.1, 3, .04), metal), keys = new THREE.Mesh(new THREE.BoxGeometry(1.44, .01, .5), dark), lid = new THREE.Group(), shell = new THREE.Mesh(new RoundedBoxGeometry(1.7, 1.12, .06, 3, .03), metal), glass = new THREE.Mesh(new THREE.PlaneGeometry(1.56, .98), screen), pad = new THREE.Mesh(new THREE.BoxGeometry(.5, .01, .28), gloss("#565f7a", { metalness: .3 }));
  base.position.y = .06; keys.position.set(0, .107, -.14); pad.position.set(0, .107, .34); shell.position.y = glass.position.y = .56; glass.position.z = .034; lid.position.set(0, .09, -.53); lid.rotation.x = -.24; lid.add(shell, glass); g.add(base, keys, pad, lid); g.traverse(o => { if (o instanceof THREE.Mesh) o.castShadow = true; }); return g;
}
/** Scatter a query to every laptop, gather the answers, and name the one that stays silent. */
function cluster(mode: Mode, aspect: number): Stage {
  const narrow = mode === "narrow", { scene, camera } = world(28, [0, narrow ? 7.4 : 5.9, narrow ? 11.6 : 11.6], [0, narrow ? .5 : .42, narrow ? .2 : .35], aspect), look = new THREE.Vector3(0, narrow ? .5 : .42, narrow ? .2 : .35), home = camera.position.clone(); const N = 6, OFF = 4;
  const spots = narrow ? [[-2.5, 1.7], [-3, -.75], [-1.45, -3], [1.45, -3], [3, -.75], [2.5, 1.7]] : [[-4.2, 1.35], [-4.7, -1.15], [-1.9, -2.7], [1.9, -2.7], [4.7, -1.15], [4.2, 1.35]];
  const feed = (i: number) => { const s = document.createElement("canvas"); s.width = 312; s.height = 196; const c = s.getContext("2d")!, g = c.createLinearGradient(0, 0, 0, 196); g.addColorStop(0, "#0c4a55"); g.addColorStop(1, "#0a2230"); c.fillStyle = g; c.fillRect(0, 0, 312, 196); c.strokeStyle = "#2aa6a0"; c.lineWidth = 3; c.beginPath(); c.moveTo(0, 150); c.lineTo(90, 96); c.lineTo(222, 96); c.lineTo(312, 150); c.moveTo(90, 96); c.lineTo(90, 30); c.moveTo(222, 96); c.lineTo(222, 30); c.stroke(); const x = 70 + i * 31; c.fillStyle = "#ffe3b8"; c.beginPath(); c.arc(x, 92, 11, 0, 7); c.fill(); c.beginPath(); c.roundRect(x - 13, 105, 26, 44, 9); c.fill(); c.strokeStyle = "#7dffdf"; c.lineWidth = 4; c.strokeRect(x - 24, 70, 48, 88); const t = new THREE.CanvasTexture(s); t.colorSpace = THREE.SRGBColorSpace; return t; };
  const make = () => { const g = new THREE.Group(), screens = spots.map(([x, z], i) => { const m = i === OFF ? new THREE.MeshBasicMaterial({ color: "#0b0d14" }) : new THREE.MeshBasicMaterial({ map: feed(i) }); const l = laptop(m); l.position.set(x, 0, z); l.rotation.y = Math.atan2(-x * .55, 9 - z * 1.0); l.scale.setScalar(narrow ? 1.02 : 1.12); g.add(l); return m; });
    const hub = new THREE.Group(); [[1.02, .22, 0], [.86, .5, .25]].forEach(([r, h, y], i) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(r, r, h, 64), gloss(i ? "#232a40" : "#151a2a", { metalness: .4 })); m.position.y = y + h / 2; m.castShadow = true; hub.add(m); });
    const arcs = spots.map((_, i) => { const a = new THREE.Mesh(new THREE.TorusGeometry(.66, .065, 14, 30, Math.PI * 2 / N - .17), glowMaterial("#19d3b0")); a.rotation.x = -Math.PI / 2; a.rotation.z = Math.PI + .1 - (i + 1) * Math.PI * 2 / N + Math.PI * 2 / N * .5 - .9; a.position.y = .77; hub.add(a); return a; }); hub.position.z = narrow ? -.2 : -.1; g.add(hub); return { g, screens, arcs }; };
  const top = make(), low = make(); scene.add(top.g); floor(scene, low.g, .86);
  const paths = spots.map(([x, z]) => new THREE.QuadraticBezierCurve3(new THREE.Vector3(x * .14, .5, z * .14), new THREE.Vector3(x * .55, 1.5, z * .5), new THREE.Vector3(x * .86, .28, z * .84)));
  const lines = paths.map((p, i) => { const m = new THREE.Mesh(new THREE.TubeGeometry(p, 50, .017, 8), new THREE.MeshBasicMaterial({ color: i === OFF ? "#5a3a3a" : "#2c6f78", transparent: true })); scene.add(m); return m; });
  const beads = paths.flatMap((_, i) => Array.from({ length: 9 }, (_, k) => { const m = new THREE.Mesh(new THREE.SphereGeometry(.095 * (1 - k * .085), 20, 14), glowMaterial("#ffffff")); scene.add(m); return { m, i, k }; }));
  const ask = 1.5, back = [2.3, 2.9, 2.1, 3.1, 99, 2.6], trip = .95;
  return { scene, camera, seconds: 8, bloom: .5,
    update(t) {
      camera.position.set(home.z * .09, home.y, home.z); camera.lookAt(look); const fade = 1 - ease(7.3, 7.9, t);
      for (const { m, i, k } of beads) { const out = (t - .45 - k * .028) / (ask - .45), home_ = (t - back[i] - k * .028) / trip; let u = -1, c = "#8fb8ff"; if (out > 0 && out < 1) u = swift(out); else if (home_ > 0 && home_ < 1) { u = 1 - swift(home_); c = "#2effc8"; } m.visible = u >= 0; if (!m.visible) continue; m.position.copy(paths[i].getPointAt(clamp(u))); const mat = m.material as THREE.MeshBasicMaterial; mat.color.set(c).multiplyScalar(2.3 - k * .17); mat.opacity = 1 - k * .1; }
      for (const set of [top, low]) { set.screens.forEach((m, i) => { if (i === OFF) return; const hit = ease(ask - .05, ask + .1, t) * (1 - ease(ask + .25, back[i] + .1, t)); m.color.setScalar(.85 + hit * .8); }); set.arcs.forEach((m, i) => { const late = i === OFF, on = late ? ease(4.3, 4.5, t) : ease(back[i] + trip - .05, back[i] + trip + .12, t), mat = m.material as THREE.MeshBasicMaterial; mat.color.set(late ? "#ffab3d" : "#19d3b0").multiplyScalar(.12 + on * fade * (late ? 1.9 + .4 * Math.sin(t * 9) : 1.9)); }); }
    },
    draw(f, t) { const on = 1 - ease(7.3, 7.8, t), p = f.at(new THREE.Vector3(spots[OFF][0], 1.95, spots[OFF][1])); label(f, p[0], p[1] - (f.mode === "narrow" ? 14 : 0), "No answer", "#ffb454", ease(4.3, 4.7, t) * on, undefined, true); const q = f.at(new THREE.Vector3(0, 1.65, 0)); label(f, q[0], f.mode === "narrow" ? 372 : q[1] - 6, t < 2 ? "Search every laptop" : t < 4.3 ? `${back.filter(b => b + trip < t).length} of 6 answered` : "5 of 6 answered", "#9fe9dc", ease(.15, .5, t) * on); } };
}

/** Columnar storage: the answer needs one column of twelve, so only that one is read, then counted. */
function scan(mode: Mode, aspect: number): Stage {
  const narrow = mode === "narrow", { scene, camera } = world(26, narrow ? [0, 9.6, 16.4] : [0, 7.2, 14.4], narrow ? [0, 1.5, .3] : [0, .9, .1], aspect), home = camera.position.clone(), look = new THREE.Vector3(...(narrow ? [0, 1.5, .3] : [0, .9, .1]) as [number, number, number]);
  const cols = 12, rows = 40, pick = 4, counts = [12, 9, 7, 5, 4, 3], rnd = random(21), groups = counts.flatMap((n, g) => Array(n).fill(g)); for (let i = rows - 1; i; i--) { const j = Math.floor(rnd() * (i + 1)); [groups[i], groups[j]] = [groups[j], groups[i]]; }
  const colors = [.72, .52, .34, .2, .08, .93].map(spectrum), cell = new RoundedBoxGeometry(.3, .16, .135, 2, .03), ox = narrow ? -2.35 : -4.15, oz = .1, X = (c: number) => ox + (c - 5.5) * .36, Z = (r: number) => oz + (r - 19.5) * .158;
  const rest = new THREE.InstancedMesh(cell, gloss("#39415c", { roughness: .5 }), (cols - 1) * rows), o = new THREE.Object3D(); let n = 0; const shade = new THREE.Color(), tint: number[] = []; for (let c = 0; c < cols; c++) if (c !== pick) for (let r = 0; r < rows; r++) { o.position.set(X(c), .08, Z(r)); o.updateMatrix(); rest.setMatrixAt(n, o.matrix); tint[n] = .6 + rnd() * .55; rest.setColorAt(n++, shade.setScalar(tint[n - 1])); } rest.castShadow = rest.receiveShadow = true; scene.add(rest);
  const cells = groups.map(g => { const m = new THREE.Mesh(cell, gloss(colors[g])); m.castShadow = true; scene.add(m); return m; }); floor(scene);
  const beam = new THREE.Mesh(new THREE.PlaneGeometry(.52, 1.05), new THREE.MeshBasicMaterial({ color: new THREE.Color("#fff2b8"), transparent: true, opacity: .55, side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending })), bar = new THREE.Mesh(new THREE.BoxGeometry(.5, .05, .05), glowMaterial("#ffe27a", 2.6)); scene.add(beam, bar);
  const seen = Array(6).fill(0), slot = groups.map(g => seen[g]++), gx = (g: number) => (narrow ? 1.0 : 1.35) + g * (narrow ? .58 : .78), W = narrow ? 1.5 : 2.05, H = narrow ? 1.5 : 1.9;
  for (let g = 0; g < 6; g++) { const pad = new THREE.Mesh(new RoundedBoxGeometry(.3 * W + .1, .05, .135 * W + .14, 2, .02), gloss("#1c2233")); pad.position.set(gx(g), .025, .9); pad.receiveShadow = true; scene.add(pad); }
  return { scene, camera, seconds: 9, bloom: .28,
    update(t) {
      camera.position.set(home.z * .05, home.y, home.z); camera.lookAt(look); const u = clamp((t - 1.5) / 2), z = Z(0) - .2 + u * (Z(rows - 1) - Z(0) + .4), on = t > 1.45 && t < 3.6 ? 1 : 0; beam.visible = bar.visible = !!on; beam.position.set(X(pick), .55, z); bar.position.set(X(pick), .2, z); const back = ease(7.9, 8.7, t);
      cells.forEach((m, r) => { const read = ease(1.5 + r / rows * 2, 1.65 + r / rows * 2, t), go = clamp((t - 3.7 - slot[r] * .075 - groups[r] * .05) / .75), e = swift(go), away = 1 - back, mat = m.material as THREE.MeshPhysicalMaterial, h = .16 * H;
        const lift = .08 + read * .09 * (1 - go); if (back > 0) { m.position.set(mix(gx(groups[r]), X(pick), swift(back)), mix(.05 + h * (slot[r] + .5), .08, swift(back)) + Math.sin(Math.PI * back) * 1.1, mix(.9, Z(r), swift(back))); const k = 1 - swift(back); m.scale.set(mix(1, W, k), mix(1, H, k), mix(1, W, k)); } else { m.position.set(mix(X(pick), gx(groups[r]), e), mix(lift, .05 + h * (slot[r] + .5), e) + Math.sin(Math.PI * go) * 1.5, mix(Z(r), .9, e)); m.scale.set(mix(1, W, e), mix(1, H, e), mix(1, W, e)); }
        const show = read * (1 - ease(8.4, 8.9, t)); mat.color.set("#39415c").lerp(shade.set(colors[groups[r]]), show); const win = groups[r] === 0 ? ease(5.9, 6.2, t) * away : 0; mat.emissive.set(colors[groups[r]]).multiplyScalar(show * .12 + win * .4); });
    },
    draw(f, t) {
      const { c, W: w } = f, narrowF = f.mode === "narrow", y = narrowF ? 52 : 50, size = narrowF ? 21 : 20, off = 1 - ease(8.3, 8.8, t); c.save(); c.globalAlpha = off; const ask = "Which zone had the most pickups?", sql = "SELECT zone, count(*) FROM trips GROUP BY zone"; c.font = `500 ${size}px PlexSans`; c.textAlign = "left"; const x = narrowF ? 40 : 60; c.fillStyle = "#ffffff"; c.fillText(ask.slice(0, Math.floor(clamp((t - .1) / .8) * ask.length)), x, y); c.font = `400 ${size * .88}px PlexMono`; c.fillStyle = "#ffd98a"; c.globalAlpha = off * ease(.95, 1.3, t); c.fillText(sql, x, y + size * 1.55); c.restore();
      const a = f.at(new THREE.Vector3(X(pick), .2, Z(rows - 1) + .32)); label(f, a[0], a[1] + 20, "Reads 1 column of 12", "#ffe08a", ease(1.5, 1.8, t) * (1 - ease(4.6, 5, t))); const b = f.at(new THREE.Vector3(gx(0), .05 + .16 * H * 12, .9)); label(f, b[0] + (narrowF ? 8 : 0), b[1] - 26, "Answer", colors[0], ease(5.9, 6.3, t) * (1 - ease(7.7, 8, t)), undefined, true);
    } };
}

/** Evidence around a claim. Sources that agree gather on one side, those that disagree on the other. */
function graph(mode: Mode, aspect: number): Stage {
  const narrow = mode === "narrow", { scene, camera } = world(28, [0, 1.3, narrow ? 14.2 : 9.7], [0, 0, 0], aspect), rnd = random(5), kinds = [["#3f8cff", 12, -1], ["#ff8243", 9, 1], ["#8791ad", 6, 0]] as const;
  const nodes: { p: THREE.Vector3; kind: number; r: number; parent: number }[] = [{ p: new THREE.Vector3(), kind: -1, r: .62, parent: -1 }];
  kinds.forEach(([, count, side], k) => { const hubs: number[] = []; for (let i = 0; i < count; i++) { const first = i < (k === 2 ? 3 : 4), parent = first ? 0 : hubs[i % hubs.length]; const from = nodes[parent].p, dir = new THREE.Vector3(side * (narrow ? .62 : 1.25) + (rnd() - .5) * (side ? 1 : 1.5), (k === 2 ? (i % 2 ? 1 : -1) * .9 : 0) + (rnd() - .5) * 1.7, (rnd() - .5) * 2).normalize().multiplyScalar(first ? 1.9 + rnd() * .5 : 1.15 + rnd() * .5); nodes.push({ p: from.clone().add(dir), kind: k, r: first ? .25 + rnd() * .07 : .14 + rnd() * .07, parent }); if (first) hubs.push(nodes.length - 1); } });
  for (let step = 0; step < 260; step++) nodes.forEach((a, i) => { if (!i) return; const push = new THREE.Vector3(); nodes.forEach((b, j) => { if (i === j) return; const d = a.p.clone().sub(b.p), l = Math.max(.1, d.length()), want = (a.r + b.r) + .62; if (l < want) push.add(d.multiplyScalar((want - l) / l * .2)); }); const home = nodes[a.parent], d = home.p.clone().sub(a.p), l = d.length(), rest = a.parent ? 1.05 : 2.0; push.add(d.multiplyScalar((l - rest) / l * .08)); a.p.add(push); a.p.y = clamp(a.p.y, -1.75, 1.75); });
  const all = new THREE.Group(); scene.add(all); const color = (k: number) => k < 0 ? "#f4f6ff" : kinds[k][0];
  const balls = nodes.map(nd => { const m = new THREE.Mesh(new THREE.SphereGeometry(nd.r, 48, 32), gloss(color(nd.kind), { roughness: .2 })); m.position.copy(nd.p); m.castShadow = m.receiveShadow = true; all.add(m); return m; });
  nodes.forEach((nd, i) => { if (!i) return; const a = nodes[nd.parent].p, d = nd.p.clone().sub(a), m = new THREE.Mesh(new THREE.CylinderGeometry(.022, .022, d.length(), 10), new THREE.MeshBasicMaterial({ color: new THREE.Color(color(nd.kind)).multiplyScalar(.62) })); m.position.copy(a).addScaledVector(d, .5); m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), d.clone().normalize()); all.add(m); });
  const halo = new THREE.Mesh(new THREE.TorusGeometry(.86, .022, 12, 90), glowMaterial("#ffffff", 1.6)); all.add(halo);
  const pulses = nodes.map((nd, i) => { const m = new THREE.Mesh(new THREE.SphereGeometry(.075, 16, 12), glowMaterial(color(nd.kind), 3)); all.add(m); return m; }), centre = kinds.map((_, k) => { const g = nodes.filter(x => x.kind === k); return g.reduce((s, x) => s.add(x.p), new THREE.Vector3()).divideScalar(g.length); });
  return { scene, camera, seconds: 8, bloom: .42,
    update(t) { const w = t / 8 * Math.PI * 2; all.rotation.set(Math.sin(w) * .07, Math.sin(w) * .42, 0); halo.rotation.set(.5 + Math.sin(w) * .3, w, 0);
      nodes.forEach((nd, i) => { if (!i) { pulses[i].visible = false; return; } const u = (t / 2 + i * .381) % 1, v = swift(u); pulses[i].position.lerpVectors(nd.p, nodes[nd.parent].p, v); (pulses[i].material as THREE.MeshBasicMaterial).opacity = Math.sin(Math.PI * u); const m = balls[i].material as THREE.MeshPhysicalMaterial; m.emissive.copy(m.color).multiplyScalar(.12 + .3 * Math.max(0, 1 - u * 5)); }); (balls[0].material as THREE.MeshPhysicalMaterial).emissive.set("#8fa0ff").multiplyScalar(.04 + .03 * Math.sin(w * 4)); },
    draw(f) { const small = f.mode === "narrow"; if (small) { [["Supports", 110], ["Not enough", 320], ["Contradicts", 528]].forEach(([s, x], i) => label(f, x as number, 384, s as string, ["#7db2ff", "#aab3cb", "#ff9f6b"][i])); } else { label(f, 106, 225, "Supports", "#7db2ff"); label(f, 884, 225, "Contradicts", "#ff9f6b"); label(f, 500, 426, "Not enough to say", "#aab3cb"); } const p = f.at(new THREE.Vector3()); f.c.save(); f.c.fillStyle = "#1a2040"; f.c.textAlign = "center"; f.c.font = `600 ${small ? 21 : 25}px PlexSans`; f.c.fillText("Claim", p[0], p[1] + 8); f.c.restore(); } };
}

/** A globe of land points inside a ring that plays like a spectrum analyser. */
function globe(mode: Mode, aspect: number, land: number[][][][]): Stage {
  const narrow = mode === "narrow", { scene, camera } = world(28, [0, narrow ? 4.6 : 3.3, narrow ? 15.4 : 11], [0, 0, 0], aspect), look = new THREE.Vector3(0, narrow ? 0 : -.02, 0); camera.lookAt(look); const R = 1.95, s = document.createElement("canvas"); s.width = 1440; s.height = 720; const c = s.getContext("2d")!; c.fillStyle = "#fff"; c.beginPath(); for (const poly of land) for (const ring of poly) { ring.forEach(([x, y], i) => c[i ? "lineTo" : "moveTo"]((x + 180) * 4, (90 - y) * 4)); c.closePath(); } c.fill("evenodd"); const px = c.getImageData(0, 0, 1440, 720).data;
  const tilt = new THREE.Group(), earth = new THREE.Group(); tilt.rotation.z = -.3; tilt.add(earth); scene.add(tilt); const core = new THREE.Mesh(new THREE.SphereGeometry(R * .985, 96, 64), gloss("#131a3a", { roughness: .42 })); earth.add(core);
  const spots: THREE.Vector3[] = [], M = 9000; for (let i = 0; i < M; i++) { const y = 1 - 2 * (i + .5) / M, lat = Math.asin(y), lon = ((i * 2.399963) % (Math.PI * 2)) - Math.PI, u = Math.floor((lon / Math.PI + 1) * 720) % 1440, v = Math.floor((.5 - lat / Math.PI) * 720); if (px[(v * 1440 + u) * 4 + 3] > 120) spots.push(new THREE.Vector3(Math.sin(lon) * Math.cos(lat), y, Math.cos(lon) * Math.cos(lat))); }
  const dots = new THREE.InstancedMesh(new THREE.CylinderGeometry(.026, .026, .03, 6), new THREE.MeshStandardMaterial({ color: "#ffffff", roughness: .4 }), spots.length), o = new THREE.Object3D(), up = new THREE.Vector3(0, 1, 0), col = new THREE.Color(); spots.forEach((p, i) => { o.position.copy(p).multiplyScalar(R); o.quaternion.setFromUnitVectors(up, p); o.updateMatrix(); dots.setMatrixAt(i, o.matrix); dots.setColorAt(i, col.set(spectrum(.1 + (1 - p.y) * .17)).lerp(new THREE.Color("#ffffff"), .25)); }); earth.add(dots);
  const cities = [[35.7, 139.7], [48.9, 2.3], [-23.5, -46.6], [19.1, 72.9], [40.7, -74], [-1.3, 36.8], [-33.9, 151.2], [51.5, -.1], [34, -118.2], [30, 31.2]].map(([a, b]) => { const la = a * Math.PI / 180, lo = b * Math.PI / 180, p = new THREE.Vector3(Math.sin(lo) * Math.cos(la), Math.sin(la), Math.cos(lo) * Math.cos(la)), g = new THREE.Group(); g.position.copy(p).multiplyScalar(R); g.quaternion.setFromUnitVectors(up, p); const pin = new THREE.Mesh(new THREE.CylinderGeometry(.014, .022, .42, 10), glowMaterial("#ffd23f", 2)); pin.position.y = .21; const head = new THREE.Mesh(new THREE.SphereGeometry(.05, 16, 12), glowMaterial("#fff0b8", 2.6)); head.position.y = .44; const waves = [0, 1].map(() => { const w = new THREE.Mesh(new THREE.TorusGeometry(1, .03, 8, 48), glowMaterial("#ffd23f", 1.6)); w.rotation.x = Math.PI / 2; w.position.y = .05; g.add(w); return w; }); g.add(pin, head); earth.add(g); return waves; });
  const K = 144, rad = 2.75, make = () => { const m = new THREE.InstancedMesh(new RoundedBoxGeometry(.085, 1, .085, 2, .03), gloss("#ffffff", { roughness: .35, emissive: "#ffffff", emissiveIntensity: 0 }), K); for (let i = 0; i < K; i++) m.setColorAt(i, col.set(spectrum(.5 - .5 * Math.cos(i / K * Math.PI * 2)))); return m; }, ring = make(); ring.castShadow = true; const tray = new THREE.Mesh(new THREE.TorusGeometry(rad, .05, 16, 160), gloss("#20273d", { metalness: .5 })); tray.rotation.x = Math.PI / 2; const halo = new THREE.Group(); halo.add(ring, tray); halo.rotation.set(.1, 0, .13); halo.position.y = -.25; scene.add(halo);
  return { scene, camera, seconds: 10, bloom: .34,
    update(t) { const w = t / 10 * Math.PI * 2; earth.rotation.y = w - 1.2; cities.forEach((ws, i) => ws.forEach((m, k) => { const u = (t / 2 + i * .27 + k * .5) % 1; m.scale.setScalar(.05 + u * .4); (m.material as THREE.MeshBasicMaterial).opacity = (1 - u) ** 1.5; }));
      for (let i = 0; i < K; i++) { const a = i / K * Math.PI * 2, beat = .5 + .5 * Math.sin(w * 10), v = Math.abs(Math.sin(a * 5 + w * 3) * .42 + Math.sin(a * 11 - w * 5) * .32 + Math.sin(a * 23 + w * 8) * .26), h = .08 + v * (.72 + beat * .42); o.position.set(Math.sin(a) * rad, h / 2 + .03, Math.cos(a) * rad); o.quaternion.identity(); o.rotation.y = a; o.scale.set(1, h, 1); o.updateMatrix(); ring.setMatrixAt(i, o.matrix); } o.scale.setScalar(1); ring.instanceMatrix.needsUpdate = true; } };
}
export const STAGES: Record<string, (mode: Mode, aspect: number, land: number[][][][]) => Stage> = { hero, "orbit-edge-x": cluster, "nyc-taxi-insight-agent": scan, sciverify: graph, globeradio: globe };
