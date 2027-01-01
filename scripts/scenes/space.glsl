#version 300 es
precision highp float;
out vec4 frag;
uniform vec2 uSize;      // panel size in page units
uniform float uScale;    // pixels per unit
uniform float uTop;      // where the panel starts on the page
uniform vec2 uSun;       // the sun, in page units
uniform float uT;        // 0..1 through the loop
uniform int uKind;
uniform vec3 uBody[4];   // x, y, radius of each body, in panel units
uniform int uBodies;
uniform float uOrbits[12];
uniform int uOrbitCount;
uniform sampler2D uLand;
uniform vec2 uFade;      // nebula fades out near the top or bottom edge
uniform vec4 uText[2];     // where words sit, so orbits stay clear of them
#define PI 3.14159265
#define TAU 6.28318531

float hash(vec3 p) { p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
float hash2(vec2 p) { return hash(vec3(p, 7.13)); }
float noise(vec3 p) {
  vec3 i = floor(p), f = fract(p); f = f * f * f * (f * (f * 6. - 15.) + 10.);
  return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
float fbm(vec3 p) { float a = .5, s = 0.; for (int i = 0; i < 6; i++) { s += a * noise(p); p = p * 2.03 + 11.7; a *= .5; } return s; }
float ridge(vec3 p) { float a = .5, s = 0.; for (int i = 0; i < 6; i++) { s += a * (1. - abs(noise(p) * 2. - 1.)); p = p * 2.07 + 5.1; a *= .5; } return s; }
mat2 rot(float a) { float c = cos(a), s = sin(a); return mat2(c, -s, s, c); }

float clearOf(vec2 local) { float c = 1.; for (int i = 0; i < 2; i++) if (uText[i].z > 0.) { vec2 q = max(abs(local - uText[i].xy) - uText[i].zw, 0.); c *= smoothstep(6., 46., length(q)); } return c; }
vec3 sky(vec2 g, vec2 local) {
  float quiet = mix(.14, 1., clearOf(local));
  vec3 c = vec3(.0042, .0062, .0125);
  float keep = smoothstep(0., uFade.x + 1., local.y) * smoothstep(0., uFade.y + 1., uSize.y - local.y);
  vec3 q = vec3(g * .0021, 3.7);
  float w = fbm(q + 2. * fbm(q * 1.3 + 4.));
  float cloud = smoothstep(.42, .95, w);
  float tone = fbm(vec3(g * .0011, 9.1));
  c += keep * cloud * mix(vec3(.003, .034, .046), vec3(.062, .021, .008), smoothstep(.38, .62, tone)) * (.55 + .8 * ridge(q * 2.6));
  for (int k = 0; k < 3; k++) {
    float cell = k == 0 ? 15. : k == 1 ? 34. : 120.;
    vec2 id = floor(g / cell), f = g / cell - id;
    float h = hash2(id + float(k) * 91.);
    if (h < (k == 0 ? .42 : k == 1 ? .5 : .55)) continue;
    vec2 at = vec2(hash2(id + 3.1), hash2(id + 8.7)) * .7 + .15;
    float d = length(f - at) * cell, b = pow(hash2(id + 5.5), 3.);
    float size = k == 0 ? .5 : k == 1 ? .75 : 1.1;
    vec3 tint = mix(vec3(1., .78, .55), vec3(.66, .84, 1.), hash2(id + 1.9));
    float tw = k == 2 ? .75 + .25 * sin(TAU * (uT * 2. + h * 7.)) : 1.; tint *= quiet;
    c += tint * exp(-d * d / (size * size)) * (.1 + b * (k == 0 ? .5 : 1.1)) * tw;
    if (k == 2) { vec2 v = abs(f - at) * cell; c += tint * b * .35 * tw * (exp(-v.x * 1.6) * exp(-v.y * .28) + exp(-v.y * 1.6) * exp(-v.x * .28)); }
  }
  return c;
}

vec3 orbits(vec2 g) {
  float clear = clearOf(g - vec2(0, uTop));
  float d = length(g - uSun), a = atan(g.y - uSun.y, g.x - uSun.x); vec3 c = vec3(0);
  for (int i = 0; i < uOrbitCount; i++) {
    float e = abs(d - uOrbits[i]);
    c += vec3(1., .78, .5) * (smoothstep(1.35, .35, e) * .13 + exp(-e * .35) * .012);
  }
  return c * clear;
}

// A third of a turn per loop, on ground that repeats every third, so the spin never jumps.
vec3 wrap3(vec3 n, float turn) { float lon = atan(n.x, n.z) * 3. + turn * TAU; return vec3(cos(lon) * .36 * cos(asin(clamp(n.y, -1., 1.))) , n.y, sin(lon) * .36 * cos(asin(clamp(n.y, -1., 1.)))); }

vec4 planet(vec2 p, vec3 body, vec3 light, int kind) {
  vec2 q = (p - body.xy) / body.z; q.y = -q.y;
  float r = length(q), aa = 1.3 / (body.z * uScale);
  vec3 air = kind == 1 ? vec3(.25, .95, .85) : kind == 2 ? vec3(1., .55, .2) : kind == 3 ? vec3(.3, .6, 1.) : kind == 4 ? vec3(1., .5, .22) : vec3(.35, .65, 1.);
  float thick = kind == 2 ? .45 : 1.;
  if (r > 1. + aa) {
    float halo = exp(-(r - 1.) * (kind == 5 ? 15. : 11.)) * smoothstep(-.35, .9, dot(q / r, light.xy));
    return vec4(air * halo * .55 * thick, 0.);
  }
  float z = sqrt(max(0., 1. - r * r)); vec3 n = vec3(q, z), s = n;
  s.xy *= rot(kind == 5 ? -.38 : kind == 2 ? .42 : kind == 1 ? -.3 : .25);
  s.yz *= rot(kind == 5 ? .3 : .35);
  float day = dot(n, light), lit = smoothstep(-.12, .55, day) * max(day + .1, 0.);
  vec3 col = vec3(0), glow = vec3(0); float gloss = 0.;
  if (kind == 1) { // cold, cracked and banded
    vec3 m = wrap3(s, uT) * 3.1; float warp = fbm(m * 1.4 + 3.), a = ridge(m * 1.5 + warp * 1.7), b = fbm(m * 3.6 + a * 2.);
    col = mix(vec3(.012, .07, .09), vec3(.05, .34, .34), smoothstep(.42, .78, a)); col = mix(col, vec3(.62, .93, .86), smoothstep(.74, .93, a + b * .16)); col *= .55 + b;
    col = mix(col, vec3(.8, .97, .95), smoothstep(.74, .9, abs(s.y) + b * .2)); gloss = .35;
  } else if (kind == 2) { // a planet that is one city
    vec3 m = wrap3(s, .15); float land = fbm(m * 5.2 + 2.), dense = smoothstep(.4, .64, land);
    col = mix(vec3(.02, .017, .024), vec3(.1, .066, .05), land) * (.6 + ridge(m * 9.) * .7);
    float lon = (atan(s.x, s.z) * 3. + .15 * TAU) / TAU, lat = asin(clamp(s.y, -1., 1.)) / PI, squeeze = smoothstep(.34, .17, abs(lat));
    for (int k = 0; k < 3; k++) {
      float gx = k == 0 ? 8. : k == 1 ? 24. : 72., gy = gx * 1.5; vec2 u = vec2(lon * gx, lat * gy), id = floor(u + .5), f = abs(u - id);
      float wide = k == 0 ? .016 : k == 1 ? .05 : .15, soft = gx * .0011 / max(z, .18) / body.z * 300.;
      float road = max(smoothstep(wide + soft, wide * .3, f.x), smoothstep(wide + soft, wide * .3, f.y));
      float there = k == 0 ? 1. : smoothstep(.25, .7, dense + (hash2(mod(id, gx) + float(k)) - .5) * .7);
      if (k == 2) { float on = hash2(mod(id, gx) + 31.); road = smoothstep(.42 + soft, .1, length(f) + .12) * (.12 + 1.5 * pow(on, 3.)); }
      glow += mix(vec3(1., .4, .07), vec3(1., .66, .28), float(k) * .5) * road * there * squeeze * (k == 0 ? .5 : k == 1 ? .5 : 1.) * (.14 + dense);
      if (k < 2) { // traffic
        float dir = mod(id.y, 2.) < 1. ? 1. : -1., cars = fract(u.x * (k == 0 ? 3. : 1.) - dir * uT * (k == 0 ? 6. : 4.) + hash2(vec2(id.y, 4.)));
        glow += vec3(1., .74, .2) * (smoothstep(.13, .0, abs(cars - .5)) * 3.4 + smoothstep(.0, .5, dir > 0. ? cars : 1. - cars) * step(dir > 0. ? cars : 1. - cars, .5) * .5) * smoothstep((k == 0 ? .055 : .09) + soft, 0., f.y) * (k == 0 ? 1.5 : .8) * squeeze * step(.2, dense + (k == 0 ? .4 : 0.));
      }
    }
    vec2 u = vec2(lon * 210., lat * 300.); float spark = hash2(floor(vec2(mod(u.x, 210.), u.y)));
    glow += vec3(1., .74, .42) * step(.8, spark) * dense * squeeze * smoothstep(.5, .1, length(fract(u) - .5)) * .9;
    glow *= mix(1.15, .2, smoothstep(.05, .7, day)) * (.35 + .65 * z);
  } else if (kind == 3 || kind == 4) { // two gas worlds
    vec3 m = wrap3(s, kind == 3 ? uT : -uT); float w = fbm(m * 2.6 + (kind == 3 ? 1. : 20.)), w2 = fbm(m * 6. + w * 3.);
    float band = .5 + .5 * sin((s.y + (w - .5) * .36 + (w2 - .5) * .09) * (kind == 3 ? 15. : 19.)), fine = fbm(vec3(m.xz * 1.5, s.y * 17. + w * 4.));
    col = kind == 3 ? mix(vec3(.02, .1, .36), vec3(.24, .6, .95), band * .75 + fine * .3) : mix(vec3(.34, .07, .02), vec3(1., .56, .2), band * .75 + fine * .3);
    col = mix(col, vec3(.95, .93, .88), smoothstep(.62, .95, band * .6 + w2 * .6) * .5);
  } else { // Earth
    float lon = atan(s.x, s.z) / TAU - uT, lat = asin(clamp(s.y, -1., 1.)) / PI; vec2 uv = vec2(fract(lon + .5), .5 - lat);
    float land = smoothstep(.35, .65, textureLod(uLand, uv, 0.).r); vec3 e = vec3(cos(lon * TAU) * cos(lat * PI), s.y, sin(lon * TAU) * cos(lat * PI));
    float h = fbm(e * 5.), dry = smoothstep(.1, .0, abs(abs(lat) - .13)) * smoothstep(.35, .6, h + .1);
    vec3 green = mix(vec3(.03, .13, .05), vec3(.12, .25, .08), h); green = mix(green, vec3(.52, .36, .17), dry); green = mix(green, vec3(.85, .9, .95), smoothstep(.34, .4, abs(lat) + h * .04));
    col = mix(mix(vec3(.006, .045, .15), vec3(.02, .16, .34), smoothstep(.3, .7, fbm(e * 3. + 5.))), green * 1.25, land); gloss = (1. - land) * .8;
    vec3 m = wrap3(s, uT); float cloud = smoothstep(.5, .78, fbm(m * 4.4 + 2.2 * fbm(m * 3. + 8.))); col = mix(col, vec3(.95), cloud * .8); gloss *= 1. - cloud;
    glow = vec3(1., .66, .3) * land * smoothstep(.62, .8, noise(e * 46.)) * smoothstep(.15, -.15, day) * (1. - cloud) * .9;
    for (int i = 0; i < 5; i++) { // stations on the air
      vec2 city = i == 0 ? vec2(139., 36.) : i == 1 ? vec2(2., 49.) : i == 2 ? vec2(-46., -23.) : i == 3 ? vec2(78., 20.) : vec2(-74., 41.); city *= PI / 180.;
      vec3 c = vec3(cos(city.x) * cos(city.y), sin(city.y), sin(city.x) * cos(city.y)); float a = acos(clamp(dot(e, c), -1., 1.));
      glow += vec3(1., .8, .45) * smoothstep(.05, .0, a) * 2.5;
      for (int k = 0; k < 3; k++) { float ph = fract(uT * 3. + float(k) / 3. + float(i) * .21); glow += vec3(1., .72, .34) * smoothstep(.022, .004, abs(a - ph * .62)) * pow(1. - ph, 1.4) * 1.5; }
    }
  }
  vec3 h = normalize(light + vec3(0, 0, 1)); float fres = pow(1. - z, 2.6);
  col = col * (lit * vec3(1.95, 1.8, 1.6) + .016) + gloss * pow(max(dot(n, h), 0.), 42.) * vec3(1., .88, .7) * .8 * step(0., day);
  col += air * fres * smoothstep(-.3, .8, day) * .75 * thick + air * fres * .025 + glow;
  return vec4(col, smoothstep(1. + aa, 1. - aa, r));
}

vec3 eclipse(vec2 p, vec3 body, inout vec3 back) {
  vec2 q = (p - body.xy) / body.z; q.y = -q.y; float r = length(q); vec2 d = q / max(r, 1e-4); vec3 c = vec3(0);
  float aa = 1.2 / (body.z * uScale), out_ = max(r - 1., 0.);
  float rays = 0.;
  for (int k = 0; k < 2; k++) { // crossfade two drifts so the loop closes
    float t = uT + float(k) - 1.; vec3 m = vec3(d * 2.3, 0.) + vec3(0, 0, t * 1.5 - out_ * .28);
    float n = fbm(m + .7 * noise(m * 2.)), fine = noise(vec3(d * 17., t * 3.4 - out_ * .8)), hair = noise(vec3(d * 46., t * 4. - out_ * .5));
    rays += (k == 0 ? uT : 1. - uT) * (pow(n * 1.55, 3.2) * (.62 + .5 * fine + .26 * hair));
  }
  float lobes = .72 + .28 * cos(2. * atan(d.y, d.x) - .5) + .12 * cos(5. * atan(d.y, d.x) + 1.);
  float fall = exp(-out_ * 2.5 / lobes) * .85 + exp(-out_ * 9.) * 1.2;
  c += mix(vec3(1., .9, .74), vec3(1., .42, .12), smoothstep(.0, 1.25, out_)) * fall * (rays * 1.55 + .1);
  c += vec3(1., .5, .2) * exp(-out_ * .95) * .05;
  c += vec3(1., .93, .82) * exp(-out_ * 46.) * 2.1;
  float an = atan(d.y, d.x); // prominences
  for (int i = 0; i < 4; i++) { float at = i == 0 ? 2.5 : i == 1 ? -.65 : i == 2 ? -2.1 : .35, g = abs(mod(an - at + PI, TAU) - PI), hgt = .05 + .028 * noise(vec3(an * 30., float(i), 2.)) ; c += vec3(1., .22, .2) * smoothstep(.1, .0, g) * smoothstep(hgt, .0, out_) * 1.5 * step(1., r); }
  float disc = smoothstep(1. + aa, 1. - aa, r);
  back = mix(back + c, vec3(.0035, .004, .007) + vec3(.02, .026, .036) * pow(r, 5.) * (.5 + .7 * fbm(vec3(q * 3., 1.))), disc);
  vec2 bead = vec2(cos(.82), sin(.82)) * 1.004; float b = length(q - bead), pulse = 1. + .1 * sin(uT * TAU);
  vec3 flare = vec3(1., .95, .86) * (exp(-b * 13.) * 2.2 + .011 / (b * b + .0035) * .5) * pulse; vec2 v = abs((q - bead) * rot(.5));
  flare += vec3(1., .86, .66) * (exp(-v.y * 75.) * exp(-v.x * 2.6) + exp(-v.x * 75.) * exp(-v.y * 3.6)) * .8 * pulse;
  back += flare * mix(1., .55, disc);
  return back;
}

// A small probe, modelled as a distance field --------------------------------
float sdBox(vec3 p, vec3 b) { vec3 q = abs(p) - b; return length(max(q, 0.)) + min(max(q.x, max(q.y, q.z)), 0.); }
float sdCyl(vec3 p, float r, float h) { vec2 d = abs(vec2(length(p.xz), p.y)) - vec2(r, h); return min(max(d.x, d.y), 0.) + length(max(d, 0.)); }
float sdRod(vec3 p, vec3 a, vec3 b, float r) { vec3 pa = p - a, ba = b - a; return length(pa - ba * clamp(dot(pa, ba) / dot(ba, ba), 0., 1.)) - r; }
vec2 pick(vec2 a, vec2 b) { return a.x < b.x ? a : b; }
vec2 probe(vec3 p) {
  float bowl = max(abs(length(p - vec3(0, 1.62, 0)) - 1.5) - .018, p.y - .62); vec2 d = vec2(bowl, 1.);
  d = pick(d, vec2(max(abs(length(p.xz) - 1.115) - .025, abs(p.y - .62) - .03), 2.));
  for (int i = 0; i < 3; i++) { float a = float(i) * TAU / 3. + .3; d = pick(d, vec2(sdRod(p, vec3(cos(a) * .8, .36, sin(a) * .8), vec3(0, 1.15, 0), .018), 2.)); }
  d = pick(d, vec2(sdCyl(p - vec3(0, 1.15, 0), .16, .05), 1.)); d = pick(d, vec2(sdCyl(p - vec3(0, .3, 0), .07, .2), 2.));
  vec3 q = p - vec3(0, -.18, 0); float a = atan(q.z, q.x), s = TAU / 10.; a = mod(a + s * .5, s) - s * .5; vec3 o = vec3(length(q.xz) * cos(a), q.y, length(q.xz) * sin(a));
  d = pick(d, vec2(max(o.x - .5, abs(q.y) - .18), 3.)); d = pick(d, vec2(max(o.x - .525, abs(abs(q.y) - .15) - .02), 2.));
  d = pick(d, vec2(sdRod(p, vec3(.4, -.2, 0), vec3(2.5, -.75, .2), .022), 2.)); for (int i = 0; i < 3; i++) { vec3 c = p - mix(vec3(1.5, -.49, .1), vec3(2.3, -.7, .18), float(i) * .5); c.xy *= rot(-1.31); d = pick(d, vec2(sdCyl(c, .13, .17), 4.)); }
  d = pick(d, vec2(sdRod(p, vec3(-.4, -.2, 0), vec3(-3.3, -.55, -.5), .016), 2.)); d = pick(d, vec2(sdBox(p - vec3(-3.3, -.55, -.5), vec3(.07)), 4.));
  d = pick(d, vec2(sdRod(p, vec3(-.3, -.25, .25), vec3(-1.25, -.85, .9), .02), 2.)); d = pick(d, vec2(sdBox(p - vec3(-1.3, -.9, .93), vec3(.17, .12, .13)), 4.)); d = pick(d, vec2(sdCyl((p - vec3(-1.3, -.9, 1.1)).xzy, .07, .08), 5.));
  vec3 g = p - vec3(0, -.18, .525); d = pick(d, vec2(sdCyl(g.xzy, .145, .014), 6.)); return d;
}
vec3 craft(vec2 p, vec3 body, vec3 light, inout vec3 back) {
  vec2 q = (p - body.xy) / body.z; q.y = -q.y; if (length(q) > 3.9) return back;
  mat2 A = rot(.72), B = rot(-.5 + .07 * sin(uT * TAU)), C = rot(-.55); vec3 ro = vec3(q, 6.), rd = vec3(0, 0, -1); float t = 0.; vec2 h = vec2(1, 0);
  #define TURN(v) v.xy *= A; v.yz *= C; v.xz *= B;
  TURN(ro) TURN(rd) vec3 L = light; TURN(L)
  for (int i = 0; i < 110; i++) { h = probe(ro + rd * t); if (h.x < .0016 || t > 12.) break; t += h.x * .8; }
  if (t > 12.) return back;
  vec3 x = ro + rd * t; vec2 e = vec2(.002, 0); vec3 n = normalize(vec3(probe(x + e.xyy).x - probe(x - e.xyy).x, probe(x + e.yxy).x - probe(x - e.yxy).x, probe(x + e.yyx).x - probe(x - e.yyx).x));
  float shade = 1., st = .03; for (int i = 0; i < 24; i++) { float k = probe(x + n * .01 + L * st).x; shade = min(shade, 9. * k / st); st += clamp(k, .03, .25); if (k < .002) break; } shade = clamp(shade, 0., 1.);
  float m = h.y; vec3 c = m < 1.5 ? vec3(.86, .87, .9) : m < 2.5 ? vec3(.34, .36, .42) : m < 3.5 ? vec3(.95, .62, .2) * (.6 + .6 * noise(x * 24.)) : m < 4.5 ? vec3(.2, .21, .25) : m < 5.5 ? vec3(.03, .08, .14) : vec3(1., .72, .25) * (.75 + .25 * sin(length(x.xy - vec2(0, -.18)) * 240.));
  float spec = pow(max(dot(reflect(rd, n), L), 0.), m > 2.5 && m < 3.5 || m > 5.5 ? 14. : 40.);
  back = c * (max(dot(n, L), 0.) * shade * vec3(2., 1.75, 1.45) + vec3(.035, .06, .095) * (.6 + .4 * n.y) + vec3(.03, .07, .1) * pow(1. + dot(rd, n), 3.)) + spec * shade * vec3(1., .85, .6) * .8; return back;
}

vec3 shoot(vec2 p) {
  vec2 g = vec2(p.x, p.y + uTop); vec3 c = sky(g, p) + orbits(g);
  if (uKind == 0) return eclipse(p, uBody[0], c);
  // sunlight reaching down the page
  c += vec3(1., .55, .25) * .018 * exp(-length(g - uSun) / 900.);
  for (int i = 0; i < uBodies; i++) {
    vec2 to = uSun - (uBody[i].xy + vec2(0, uTop)); to = normalize(to); vec3 light = normalize(vec3(to.x, -to.y, uKind == 2 ? .12 : .5));
    if (uKind == 7) { light = normalize(vec3(to.x + .55, -to.y, .75)); craft(p, uBody[i], light, c); continue; }
    int kind = uKind == 3 ? 3 + i : uKind == 4 ? 5 : uKind;
    vec4 b = planet(p, uBody[i], light, kind); c = mix(c, b.rgb, b.a) + (b.a < .001 ? b.rgb : vec3(0));
  }
  return c;
}
void main() {
  vec2 px = vec2(gl_FragCoord.x, uSize.y * uScale - gl_FragCoord.y); vec3 c = vec3(0);
  for (int i = 0; i < 4; i++) { vec2 o = vec2(i & 1, i >> 1) * .5 - .25; vec3 s = shoot((px + o) / uScale); c += 1. - exp(-s * 1.5); }
  c = pow(c / 4., vec3(1. / 2.2)); c = max(c - .05, 0.) * 1.06; c = mix(c, c * c * (3. - 2. * c), .55); c += (hash2(px) - .5) / 255. * 1.6; frag = vec4(c, 1.);
}
