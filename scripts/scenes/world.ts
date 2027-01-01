// A wall seen straight on and slightly from above. Positions are page units on the picture, plus a height off the wall.
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { GAP, LOOP, WIDTH, spectrum, type Mode } from "./plan";

export type P3 = [x: number, y: number, z: number];
export const BACK = "#0b0d16", LEAN = .36, K = 50, COS = Math.cos(LEAN), SIN = Math.sin(LEAN), SPEED = GAP;
export const clamp = (v: number, a = 0, b = 1) => Math.max(a, Math.min(b, v));
export const ease = (a: number, b: number, v: number) => { const k = clamp((v - a) / (b - a)); return k * k * (3 - 2 * k); };
export const mix = (a: number, b: number, k: number) => a + (b - a) * k;
export const at = ([x, y, z]: P3, out = new THREE.Vector3()) => out.set(x / K, -(y - z * SIN) / (K * COS), z / K);
export const gloss = (color: THREE.ColorRepresentation, more: THREE.MeshPhysicalMaterialParameters = {}) => new THREE.MeshPhysicalMaterial({ color, roughness: .55, clearcoat: .3, clearcoatRoughness: .5, ...more });
export const light = (color: THREE.ColorRepresentation, power = 2) => new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(Math.min(power, .9)), transparent: true });
/** A place on the spectrum, or an exact colour. */
export type Hue = number | string;
export const tone = (h: Hue) => typeof h === "string" ? h : spectrum(h);
export const mod = (a: number, n: number) => ((a % n) + n) % n;

/** Straight runs joined by round corners, sampled every 4 units. */
export function route(points: P3[], radius: number): P3[] {
  const out: P3[] = [], step = 4, line = (a: P3, b: P3) => { const n = Math.max(1, Math.round(Math.hypot(b[0] - a[0], b[1] - a[1]) / step)); for (let i = 0; i < n; i++) out.push([0, 1, 2].map(c => mix(a[c], b[c], i / n)) as P3); }; let from = points[0];
  for (let i = 1; i < points.length - 1; i++) { const [a, b, c] = [points[i - 1], points[i], points[i + 1]], cut = (p: P3): P3 => { const l = Math.hypot(p[0] - b[0], p[1] - b[1]), r = Math.min(radius, l / 2) / l; return [0, 1, 2].map(k => b[k] + (p[k] - b[k]) * r) as P3; }, p = cut(a), q = cut(c); line(from, p); for (let k = 0; k < 24; k++) { const t = k / 24, u = 1 - t; out.push([0, 1, 2].map(d => u * u * p[d] + 2 * u * t * b[d] + t * t * q[d]) as P3); } from = q; }
  line(from, points.at(-1)!); out.push(points.at(-1)!); return out;
}
export class Track {
  along: number[] = [0];
  constructor(public points: P3[], public start = 0) { for (let i = 1; i < points.length; i++) this.along.push(this.along[i - 1] + Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1], (points[i][2] - points[i - 1][2]) * .9)); }
  get length() { return this.along.at(-1)!; }
  spot(s: number): P3 { const d = clamp(s, 0, this.length); let lo = 0, hi = this.along.length - 1; while (lo < hi - 1) { const m = (lo + hi) >> 1; if (this.along[m] <= d) lo = m; else hi = m; } const k = (d - this.along[lo]) / (this.along[hi] - this.along[lo] || 1); return [0, 1, 2].map(c => mix(this.points[lo][c], this.points[hi][c], k)) as P3; }
}
export interface Ball { s: number; lane?: Track; u?: number; color?: string; size?: number; glow?: number; hide?: boolean; at?: P3; flat?: boolean }

export class World {
  scene = new THREE.Scene(); camera: THREE.OrthographicCamera; time = { value: 0 }; balls: { ball: THREE.Mesh; halo: THREE.Mesh; tail: THREE.Mesh[] }[] = []; ticks: ((t: number) => void)[] = [];
  halo = (() => { const c = document.createElement("canvas"); c.width = c.height = 128; const x = c.getContext("2d")!, g = x.createRadialGradient(64, 64, 0, 64, 64, 64); g.addColorStop(0, "rgba(255,255,255,.9)"); g.addColorStop(.25, "rgba(255,255,255,.34)"); g.addColorStop(.6, "rgba(255,255,255,.07)"); g.addColorStop(1, "rgba(255,255,255,0)"); x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); })();
  wall: THREE.Mesh<THREE.PlaneGeometry, THREE.ShadowMaterial>; radius: number; hue: (k: number) => Hue = () => .2;
  constructor(public mode: Mode, public W: number, public H: number) {
    this.radius = mode === "wide" ? 12 : 11; const w = W / K, h = H / K; this.camera = new THREE.OrthographicCamera(-w / 2, w / 2, h / 2, -h / 2, .1, 400); const mid = at([W / 2, H / 2, 0]); this.camera.position.set(mid.x, mid.y + Math.sin(LEAN) * 120, Math.cos(LEAN) * 120); this.camera.lookAt(mid); this.scene.background = new THREE.Color(BACK);
    const key = new THREE.DirectionalLight("#fff3e4", 2.2), rim = new THREE.DirectionalLight("#86a8ff", 1.1), reach = Math.max(w, h) / 2 + 3; key.position.set(mid.x - 7, mid.y + 12, 17); key.target.position.copy(mid); rim.position.set(mid.x + 12, mid.y - 4, 8); rim.target.position.copy(mid); key.castShadow = true; key.shadow.mapSize.set(4096, 4096); key.shadow.radius = 7; key.shadow.normalBias = .03; Object.assign(key.shadow.camera, { left: -reach, right: reach, top: reach, bottom: -reach, near: 1, far: 60 }); this.scene.add(key, key.target, rim, rim.target, new THREE.AmbientLight("#96a4ff", .3));
    const wall = this.wall = new THREE.Mesh(new THREE.PlaneGeometry(200, 300), new THREE.ShadowMaterial({ opacity: .62 })); wall.position.set(mid.x, mid.y, 0); wall.receiveShadow = true; this.scene.add(wall);
  }
  add<T extends THREE.Object3D>(part: T, place?: P3) { if (place) at(place, part.position); this.scene.add(part); return part; }
  box(x: number, y: number, z: number, w: number, h: number, d: number, material: THREE.Material, round = 8) { const m = new THREE.Mesh(new RoundedBoxGeometry(w / K, h / K / COS, d / K, 5, Math.min(round, w / 2.1, h / 2.1, d / 2.1) / K), material); m.castShadow = m.receiveShadow = true; return this.add(m, [x, y, z]); }
  ball(x: number, y: number, z: number, r: number, material: THREE.Material) { const m = new THREE.Mesh(new THREE.SphereGeometry(r / K, 48, 32), material); m.castShadow = true; return this.add(m, [x, y, z]); }
  /** A glass tube with a lit core. Hue runs along it. */
  tube(track: Track, hue: (k: number) => Hue, options: { r?: number; glass?: number; core?: number; shadow?: boolean; solid?: boolean } = {}) {
    const r = options.r ?? this.radius, v = track.points.filter((_, i) => i % 2 === 0 || i === track.points.length - 1).map(p => at(p)), curve = new THREE.CatmullRomCurve3(v, false, "centripetal"), n = Math.min(4200, Math.max(12, Math.round(track.length / 2.5)));
    const paint = (g: THREE.BufferGeometry, rows: number, ring: number, lift = 0) => { const c = new Float32Array((rows + 1) * (ring + 1) * 3), q = new THREE.Color(); for (let i = 0; i <= rows; i++) { q.set(tone(hue(i / rows))); if (lift) q.lerp(new THREE.Color("#ffffff"), lift); for (let j = 0; j <= ring; j++) c.set([q.r, q.g, q.b], (i * (ring + 1) + j) * 3); } g.setAttribute("color", new THREE.BufferAttribute(c, 3)); return g; };
    const shell = new THREE.Mesh(paint(new THREE.TubeGeometry(curve, n, r / K, 20), n, 20), new THREE.MeshPhysicalMaterial({ vertexColors: true, transparent: true, opacity: options.glass ?? .42, roughness: .42, clearcoat: .45, clearcoatRoughness: .38, envMapIntensity: .9, depthWrite: false })); shell.castShadow = options.shadow !== false; shell.renderOrder = 3;
    if (options.solid) { shell.material = new THREE.MeshPhysicalMaterial({ vertexColors: true, roughness: .55, specularIntensity: .3, clearcoat: 0, envMapIntensity: .25 }); shell.renderOrder = 0; this.scene.add(shell); return { shell, core: shell }; }
    const coreMat = new THREE.MeshBasicMaterial({ vertexColors: true }); coreMat.color.setScalar((options.core ?? 1) * .62); const core = new THREE.Mesh(paint(new THREE.TubeGeometry(curve, n, r * .36 / K, 10), n, 10), coreMat); core.renderOrder = 1; this.scene.add(shell, core); return { shell, core };
  }
  collar(p: P3, vertical: boolean, color = "#dfe6ff") { const m = new THREE.Mesh(new THREE.TorusGeometry((this.radius + 3) / K, 3.4 / K, 14, 40), gloss(color, { metalness: .85, roughness: .22 })); m.rotation[vertical ? "x" : "y"] = Math.PI / 2; m.castShadow = true; return this.add(m, p); }
  /** Marbles are drawn from a list that the panel works out for each moment. */
  marbles(list: (t: number) => Ball[], main: Track, color: string) {
    const make = () => { const ball = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), gloss("#ffffff", { roughness: .38, clearcoat: .5, clearcoatRoughness: .35, emissive: "#ffffff" })), halo = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ map: this.halo, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })), tail = Array.from({ length: 24 }, () => { const m = new THREE.Mesh(new THREE.SphereGeometry(1, 14, 10), new THREE.MeshBasicMaterial({ transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })); m.renderOrder = 2; this.scene.add(m); return m; }); ball.renderOrder = 2; halo.renderOrder = 4; this.scene.add(ball, halo); return { ball, halo, tail }; };
    this.ticks.push(t => { const now = list(t); while (this.balls.length < now.length) this.balls.push(make()); this.balls.forEach(({ ball, halo, tail }, i) => { const b = now[i], lane = b?.lane ?? main, s = b?.lane ? b.u! * b.lane.length : b?.s, gone = !b || b.hide || (!b.at && !b.lane && (s! < 0 || s! > main.length)); ball.visible = halo.visible = !gone; tail.forEach(m => m.visible = !gone); if (gone) return;
      const p = b.at ?? lane.spot(s!), size = (b.size ?? 1) * this.radius * .8, c = new THREE.Color(b.color ?? (b.lane || b.at ? color : tone(this.hue(s! / main.length)))), m = ball.material as THREE.MeshPhysicalMaterial; at(p, ball.position); ball.scale.setScalar(size / K); m.color.copy(c).lerp(new THREE.Color("#ffffff"), b.color ? .22 : .58); m.emissive.copy(m.color); m.emissiveIntensity = .2; if (b.flat) { m.color.set("#000000"); m.emissive.copy(c); m.emissiveIntensity = 1; }
      at([p[0], p[1], p[2] + 16], halo.position); halo.quaternion.copy(this.camera.quaternion); halo.scale.setScalar(size * 4.6 / K); (halo.material as THREE.MeshBasicMaterial).color.copy(c).multiplyScalar(.13 * (b.glow ?? 1));
      tail.forEach((q, k) => { const back = s! - (k + 1) * 3.6; q.visible = !b.at && back > 0; if (!q.visible) return; at(lane.spot(back), q.position); q.scale.setScalar(size * .7 * (1 - k / 25) / K); const w = q.material as THREE.MeshBasicMaterial; w.color.copy(c).multiplyScalar(.13 * (1 - k / 24) ** 1.5); }); }); });
  }
  /** Regular traffic: one marble a second, in step with the panels above and below. */
  traffic(main: Track) { const n = Math.ceil((main.length + GAP) / GAP) + 1; return (t: number) => Array.from({ length: n }, (_, i) => { const phase = mod(SPEED * t - main.start, GAP), s = phase + (i - 1) * GAP, id = mod(Math.round((SPEED * t - main.start - s) / GAP), LOOP); return { s, id }; }); }
  label(c: CanvasRenderingContext2D, x: number, y: number, words: string, color: string, options: { fill?: boolean; alpha?: number; size?: number } = {}) { const a = options.alpha ?? 1, size = options.size ?? (this.mode === "narrow" ? 21 : 18); if (a < .01) return; c.save(); c.globalAlpha = a; c.font = `600 ${size}px PlexSans`; const w = c.measureText(words).width + size * 1.5, h = size * 1.85; c.beginPath(); c.roundRect(x - w / 2, y - h / 2, w, h, h / 2); c.fillStyle = options.fill ? color : "rgba(11,13,22,.9)"; c.fill(); if (!options.fill) { c.lineWidth = 1.6; c.strokeStyle = color; c.stroke(); } c.fillStyle = options.fill ? "#0b0d16" : color; c.textAlign = "center"; c.fillText(words, x, y + size * .35); c.restore(); }
  text(c: CanvasRenderingContext2D, x: number, y: number, words: string, color: string, size: number, weight = 600) { c.save(); c.font = `${weight} ${size}px PlexSans`; c.fillStyle = color; c.textAlign = "center"; c.fillText(words, x, y + size * .35); c.restore(); }
}
