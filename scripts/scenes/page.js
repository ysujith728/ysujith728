// Runs in the browser: shader underneath, lettering and small craft on top.
async function start({ id, mode, scale, glsl, land, plan, icons }) {
  const { W, H, top, sun, bodies, kind, orbits, arcs, words, rows, seconds, fade } = plan;
  const gl2 = document.createElement("canvas"), out = document.createElement("canvas"); out.width = gl2.width = Math.round(W * scale); out.height = gl2.height = Math.round(H * scale); document.body.append(out);
  const gl = gl2.getContext("webgl2", { preserveDrawingBuffer: true, antialias: false }), prog = gl.createProgram();
  for (const [type, src] of [[gl.VERTEX_SHADER, "#version 300 es\nin vec2 a;void main(){gl_Position=vec4(a,0,1);}"], [gl.FRAGMENT_SHADER, glsl]]) { const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s)); gl.attachShader(prog, s); }
  gl.linkProgram(prog); if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(prog)); gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer()); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW); gl.enableVertexAttribArray(0); gl.bindAttribLocation(prog, 0, "a"); gl.vertexAttribPointer(gl.getAttribLocation(prog, "a"), 2, gl.FLOAT, false, 0, 0);
  const u = n => gl.getUniformLocation(prog, n), map = document.createElement("canvas"); map.width = 2048; map.height = 1024; const m = map.getContext("2d"); m.fillStyle = "#000"; m.fillRect(0, 0, 2048, 1024); m.fillStyle = "#fff"; m.beginPath();
  for (const poly of land) for (const ring of poly) { ring.forEach(([x, y], i) => m[i ? "lineTo" : "moveTo"]((x + 180) / 360 * 2048, (90 - y) / 180 * 1024)); m.closePath(); } m.fill("evenodd");
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, map); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.REPEAT);
  gl.uniform2f(u("uSize"), W, H); gl.uniform1f(u("uScale"), scale); gl.uniform1f(u("uTop"), top); gl.uniform2f(u("uSun"), ...sun); gl.uniform1i(u("uKind"), kind); gl.uniform2f(u("uFade"), ...fade);
  gl.uniform1i(u("uBodies"), bodies.length); if (bodies.length) gl.uniform3fv(u("uBody"), new Float32Array([...bodies.flat(), ...Array(12 - bodies.length * 3).fill(0)]));
  const all = [...orbits, ...arcs].filter(r => r + 40 > top - sun[1] - 0 && r < Math.hypot(W, top + H)).slice(0, 12); gl.uniform1i(u("uOrbitCount"), all.length); if (all.length) gl.uniform1fv(u("uOrbits"), new Float32Array([...all, ...Array(12 - all.length).fill(0)]));
  const pad = []; if (words) { const [x, y, w] = words[mode], two = words.split && mode === "wide", high = two ? 190 : mode === "wide" ? 340 : 400; pad.push(words.center ? x : x + w / 2, y + high / 2 + 10, w / 2, high / 2); if (two) pad.push(words.split[0] + w / 2, words.split[1] + high / 2, w / 2, high / 2); } while (pad.length < 8) pad.push(0); gl.uniform4fv(u("uText"), new Float32Array(pad));
  gl.viewport(0, 0, out.width, out.height);
  await Promise.all([300, 400, 500, 600].map(w => document.fonts.load(`${w} 40px Jost`)));
  const pics = {}; await Promise.all(Object.entries(icons).map(async ([k, src]) => { const i = new Image(); i.src = src; await i.decode(); pics[k] = i; }));
  const c = out.getContext("2d");
  const font = (w, s, sp = 0) => { c.font = `${w} ${s}px Jost`; c.letterSpacing = sp + "px"; };
  const wrap = (t, room) => t.split("\n").flatMap(line => { const r = [""]; for (const w of line.split(" ")) { const l = (r.at(-1) + " " + w).trim(); if (r.at(-1) && c.measureText(l).width > room) r.push(w); else r[r.length - 1] = l; } return r; });
  function copy(w) {
    const narrow = mode === "narrow"; let [x, y, room] = w[mode]; const mid = !!w.center, t = narrow ? 64 : 58, b = narrow ? 30 : 24, n = narrow ? 25.5 : 20;
    c.textAlign = mid ? "center" : "left";
    const para = (text, size, weight, color, lead) => { font(weight, size); c.fillStyle = color; for (const l of wrap(text, room)) { y += size * lead; c.fillText(l, x, y); } };
    para(w.title, w.split && !narrow ? 44 : t, 500, "#fff", 1.02); y += b * .45; para(w.body, b, 400, "#d5dbe8", 1.36);
    if (w.split && !narrow) { [x, y, room] = w.split; y += 8; } else y += n * .55;
    para(w.note, n, 400, "#97a2b8", 1.38); y += n * .95;
    font(600, n * 1.05); const wide = c.measureText(w.action).width + n * 2.5, tall = n * 2.2, left = mid ? x - wide / 2 : x;
    c.fillStyle = w.accent; c.beginPath(); c.roundRect(left, y, wide, tall, tall / 2); c.fill(); c.fillStyle = "#0a0c14"; c.textAlign = "center"; c.fillText(w.action, left + wide / 2, y + tall / 2 + n * .37); c.textAlign = "left"; return y + tall;
  }
  const glowDot = (x, y, r, color, a = 1) => { const g = c.createRadialGradient(x, y, 0, x, y, r); g.addColorStop(0, color); g.addColorStop(1, "transparent"); c.globalAlpha = a; c.globalCompositeOperation = "lighter"; c.fillStyle = g; c.fillRect(x - r, y - r, r * 2, r * 2); c.globalAlpha = 1; c.globalCompositeOperation = "source-over"; };
  const smooth = (a, b, v) => { v = Math.max(0, Math.min(1, (v - a) / (b - a))); return v * v * (3 - 2 * v); };
  const extra = {
    hero() {
      const [x, y, r] = bodies[0], narrow = mode === "narrow"; c.textAlign = "center"; c.fillStyle = "#fff"; font(500, r * .6, -r * .012); c.fillText("Sujith", x, y + r * .17);
      font(400, narrow ? 40 : 38); c.fillStyle = "#fff"; c.shadowColor = "#05070d"; c.shadowBlur = 18 * scale; c.fillText(narrow ? "I build backends" : "I build backends and AI software", x, H - (narrow ? 104 : 74)); if (narrow) c.fillText("and AI software", x, H - 58);
      if (!narrow) { font(400, 21); c.fillStyle = "#b9c2d4"; c.fillText("Computer science student at Amrita Vishwa Vidyapeetham", x, H - 38); } c.shadowBlur = 0; c.textAlign = "left";
    },
    // Satellites pass a short record along. One never arrives, and the next one says so.
    "orbit-edge-x"(t) {
      const [x, y, r] = bodies[0], R = r * 1.72, sq = .36, tilt = -.3, N = 6, at = a => { const ex = Math.cos(a) * R, ey = Math.sin(a) * R * sq; return [x + ex * Math.cos(tilt) - ey * Math.sin(tilt), y + ex * Math.sin(tilt) + ey * Math.cos(tilt), Math.sin(a)]; };
      const spin = i => (i + t) * Math.PI * 2 / N, hidden = p => p[2] < 0 && Math.hypot(p[0] - x, p[1] - y) < r + 1, alarm = smooth(.5, .54, t) * (1 - smooth(.8, .86, t)), blink = alarm * (.55 + .45 * Math.sin(t * Math.PI * 2 * 14));
      for (let i = 0; i < 180; i++) { const a = at(i / 180 * Math.PI * 2), b = at((i + 1) / 180 * Math.PI * 2); if (hidden(a) || hidden(b)) continue; c.strokeStyle = `rgba(127,230,211,${.12 + .2 * (a[2] + 1) / 2})`; c.lineWidth = 1.2; c.beginPath(); c.moveTo(a[0], a[1]); c.lineTo(b[0], b[1]); c.stroke(); }
      const s0 = 1, go = t / .5; // the record leaves satellite 0 and vanishes between 1 and 2
      if (t < .46) { const leg = Math.min(1.62, go * 1.75), a = spin(-.2 + leg), p = at(a), f = leg > 1.35 ? 1 - (leg - 1.35) / .27 : 1; if (!hidden(p)) { glowDot(p[0], p[1], 20, "rgba(160,255,232,.95)", f); glowDot(p[0], p[1], 5, "#fff", f); } }
      if (alarm) { c.strokeStyle = `rgba(255,189,89,${.9 * blink})`; c.lineWidth = 3; c.beginPath(); for (let k = 0; k <= 30; k++) { const p = at(spin(1 + k / 30)); c[k ? "lineTo" : "moveTo"](p[0], p[1]); } c.stroke(); }
      for (let i = 0; i < N; i++) { const p = at(spin(i)); if (hidden(p)) continue; const k = .72 + .34 * (p[2] + 1) / 2, warn = i === 2 ? alarm : 0;
        glowDot(p[0], p[1], 26 * k, warn ? `rgba(255,170,60,${.35 + .5 * blink})` : "rgba(127,230,211,.4)");
        c.save(); c.translate(p[0], p[1]); c.rotate(tilt + .2); c.scale(k, k); for (const sx of [-1, 1]) { const g = c.createLinearGradient(sx * 7, -5, sx * 21, 5); g.addColorStop(0, "#3d6fb8"); g.addColorStop(1, "#16325f"); c.fillStyle = g; c.fillRect(sx > 0 ? 8 : -22, -5, 14, 10); c.strokeStyle = "#9cc4f5"; c.lineWidth = .7; c.strokeRect(sx > 0 ? 8 : -22, -5, 14, 10); c.beginPath(); c.moveTo(sx * 15, -5); c.lineTo(sx * 15, 5); c.moveTo(sx * 5, 0); c.lineTo(sx * 8, 0); c.stroke(); }
        const g = c.createLinearGradient(0, -6, 0, 6); g.addColorStop(0, "#fff"); g.addColorStop(1, "#7d8798"); c.fillStyle = g; c.fillRect(-5, -6, 10, 12); c.fillStyle = warn > .5 ? "#ff9d2e" : "#12323a"; c.beginPath(); c.arc(0, 1, 2.6, 0, 7); c.fill(); c.restore(); }
    },
    // Evidence travels to one world or the other, and the scale between them tips.
    sciverify(t) {
      const [a, b] = bodies, colors = ["rgba(110,180,255,", "rgba(255,150,80,"]; 
      bodies.forEach(([x, y, r], side) => { for (let i = 0; i < 9; i++) { const ring = r * (1.32 + (i % 3) * .13), ang = i * 2.4 + t * Math.PI * 2 * (side ? -1 : 1), ey = Math.sin(ang) * ring * .3, ex = Math.cos(ang) * ring, til = side ? .35 : -.35, px = x + ex * Math.cos(til) - ey * Math.sin(til), py = y + ex * Math.sin(til) + ey * Math.cos(til); if (Math.sin(ang) < 0 && Math.hypot(px - x, py - y) < r + 1) continue; glowDot(px, py, 9 + i % 3 * 3, colors[side] + ".8)"); glowDot(px, py, 2.6, "#fff"); } });
    },
    contact(t) {
      const [x, y, k] = bodies[0], dx = x - k * .95, dy = y - k * 1.15, ang = -2.27; for (let i = 0; i < 4; i++) { const q = (t * 2 + i / 4) % 1, r = k * (.7 + q * 3.6); c.strokeStyle = `rgba(255,217,160,${.75 * (1 - q) * smooth(0, .12, q)})`; c.lineWidth = 2; c.beginPath(); c.arc(dx + k * .5, dy + k * .55, r, ang - .42, ang + .42); c.stroke(); }
    },
    tools(t) {
      const narrow = mode === "narrow", sz = narrow ? 58 : 50, gap = narrow ? 92 : 82, [sx, sy] = sun; c.textAlign = "left"; c.fillStyle = "#fff"; font(500, narrow ? 64 : 58); c.fillText("My tools", narrow ? 56 : 70, narrow ? 92 : 94);
      rows.forEach(([name, items], i) => { const R = arcs[i], sway = 0, lead = narrow ? 48 : 70;
        const spot = x => [x, Math.sqrt(R * R - (x - sx) ** 2) + sy - top];
        const run = -260 + ((t + i * .37) % 1) * (W + 520), way = i % 2 ? -1 : 1; for (let q = 0; q < 46; q++) { const x = (way > 0 ? run : W - run) - way * q * 4.5, f = (1 - q / 46) ** 2; if (x < -20 || x > W + 20) continue; const [px, py] = spot(x); glowDot(px, py, q ? 5 : 15, q ? "rgba(255,196,120,.75)" : "#fff3dc", q ? f : 1); }
        if (name) { const [, ly] = spot(lead); font(500, narrow ? 24 : 19); c.fillStyle = "#ffd9a0"; c.fillText(name, lead, ly - (narrow ? 70 : 66)); }
        items.forEach(({ icon, label }, j) => { const [x, y0] = spot(lead + sz / 2 + j * gap + sway + 8), y = y0 - 24 + (narrow ? 8 : 2); c.save(); c.translate(x, y); c.rotate(-Math.atan2(x - sx, R)); glowDot(0, 6, sz * .82, "rgba(255,200,130,.17)"); c.imageSmoothingQuality = "high"; c.drawImage(pics[icon], -sz / 2, -sz / 2, sz, sz);
          font(400, narrow ? 17 : 14); c.fillStyle = "#c3cbdb"; c.textAlign = "center"; c.fillText(label, 0, sz / 2 + (narrow ? 19 : 17)); c.textAlign = "left"; c.restore(); }); });
    },
  };
  globalThis.shot = async t => {
    gl.uniform1f(u("uT"), t); gl.drawArrays(gl.TRIANGLES, 0, 3); c.setTransform(1, 0, 0, 1, 0, 0); c.drawImage(gl2, 0, 0); c.setTransform(scale, 0, 0, scale, 0, 0); extra[id]?.(t); const end = words ? copy(words) : 0; globalThis.textEnd = end;
    const r = 20; if (id === "hero" || id === "contact") { c.globalCompositeOperation = "destination-in"; c.beginPath(); c.roundRect(0, id === "hero" ? 0 : -r, W, H + r, r); c.fill(); c.globalCompositeOperation = "source-over"; }
    const bytes = new Uint8Array(await (await new Promise(d => out.toBlob(d, "image/png"))).arrayBuffer()); let s = ""; for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768)); return btoa(s);
  };
}
