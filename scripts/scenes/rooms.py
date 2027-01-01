"""The rooms. Each art function draws into a space that starts at x and stands on y, about 142 wide and 100 tall."""
import math, random
from kit import *

LAND = [(62, -105, 17, 40), (44, -98, 13, 26), (22, -101, 9, 11), (-6, -60, 14, 19), (-26, -62, 16, 11), (-44, -70, 10, 5), (72, -40, 9, 16), (50, 12, 11, 20), (62, 18, 8, 12), (16, 6, 17, 22), (4, 24, 17, 17), (-20, 25, 15, 11), (58, 85, 14, 52), (42, 85, 13, 40), (25, 48, 10, 11), (20, 79, 11, 8), (30, 108, 12, 14), (12, 103, 9, 7), (-3, 116, 5, 20), (-25, 134, 11, 19), (37, 139, 6, 4), (54, -3, 5, 4)]


def security(d, g, x, y, w, t):
    d.box(x, y - 100, w, 100, "#3d6a74")
    for j in range(0, 100, 12): d.box(x, y - 100 + j, w, 1, "#335a64")
    d.box(x, y - 16, w, 16, "#2a4a55"); d.box(x, y - 17, w, 1, "#6d9aa2")
    # Someone walks from camera 1, goes missing on the stairs, then turns up on camera 5.
    missing = 3.4 < t < 5.6
    bank, sw, sh = x + 9, 38, 27
    d.box(bank - 4, y - 97, sw * 3 + 14, sh * 2 + 12, "#1b2436"); d.box(bank - 4, y - 97, sw * 3 + 14, 1, "#59708a")
    for i in range(6):
        sx, sy = bank + i % 3 * (sw + 3), y - 94 + i // 3 * (sh + 3)
        off = i == 2
        alarm = missing and i == 2
        back = "#5c1626" if alarm else "#10333c"
        g.box(sx, sy, sw, sh, back)
        far = "#8f2a35" if alarm else "#1d5a60"
        if i in (0, 1, 4, 5):
            g.box(sx, sy + 18, sw, 9, far); g.line(sx, sy + 18, sx + 6, sy + 6, far); g.line(sx + sw - 1, sy + 18, sx + sw - 7, sy + 6, far); g.line(sx + 6, sy + 6, sx + sw - 7, sy + 6, far)
        if i in (0, 1): g.box(sx + 14, sy + 8, 7, 10, "#2f8a86")
        if i == 3:
            for k in range(5): g.box(sx + 5 + k * 6, sy + 22 - k * 3, 4, 3 + k * 3, "#2f8a86" if k != int(t * 5) % 5 else "#7ff0d0")
        if i == 4: g.box(sx + 4, sy + 9, 9, 9, "#2f8a86"); g.box(sx + 26, sy + 10, 6, 8, "#2f8a86")
        if i == 5: g.box(sx + 9, sy + 11, 20, 7, "#2f8a86")
        if i == 2:
            if alarm:
                if int(t * 5) % 2: g.text(sx + 5, sy + 4, "WHERE?", c="#ffd0b0")
                for k in range(5): g.box(sx + 6 + k * 5, sy + 23 - k * 2, 5, 1, "#ff6a5a")
            else:
                for k in range(5): g.box(sx + 6 + k * 5, sy + 20 - k * 3, 5, 2 + k * 3, "#1d5a60")
                g.text(sx + 3, sy, "stairs", c="#58b8a8")
        walk = None
        if i == 0 and t < 1.7: walk = t / 1.7
        if i == 1 and 1.7 <= t < 3.4: walk = (t - 1.7) / 1.7
        if i == 4 and t >= 5.6: walk = (t - 5.6) / 2.4
        if walk is not None:
            px = sx + 2 + walk * (sw - 7)
            g.box(px, sy + 11, 4, 4, "#ffe0b0"); g.box(px - 1, sy + 15, 6, 5, "#ff9d4a"); g.box(px + (1 if int(t * 6) % 2 else -1), sy + 20, 2, 3, "#ffe0b0"); g.box(px + 3, sy + 20, 2, 3, "#ffe0b0")
            g.pen.rectangle((px - 3, sy + 8, px + 7, sy + 24), outline=rgb("#8fffd0"))
        g.box(sx + 1, sy + 1, 4, 1, "#c8fff0" if not alarm else "#ffb0a0")
    # Console
    d.box(x + 4, y - 30, w - 10, 6, "#8a6a8e"); d.box(x + 4, y - 30, w - 10, 1, "#c9a4c6"); d.box(x + 8, y - 24, w - 18, 24, "#54405f"); d.box(x + 8, y - 24, w - 18, 2, "#3a2b45")
    for i in range(12):
        on = (int(t * 3) + i * 5) % 7 < 3
        g.box(x + 15 + i * 9, y - 19, 3, 2, ["#ff6a5a", "#ffd05a", "#6af0a8"][i % 3] if on else "#3a2b45")
    for lx in (x + 12, x + w - 36):
        d.box(lx, y - 41, 20, 12, "#aab2cc"); g.box(lx + 2, y - 39, 16, 8, "#1f6f7a"); d.box(lx - 2, y - 30, 24, 1, "#dfe5f5")
        for k in range(3): g.box(lx + 3, y - 38 + k * 2, 5 + (k * 5 + int(t * 4)) % 9, 1, "#aef5e6")
    cx = x + w // 2 - 2
    back_view(d, cx, y - 8, "#e07b39", tap=int(t * 5) % 2)
    d.box(cx - 13, y - 14, 26, 9, "#2c2440"); d.box(cx - 13, y - 14, 26, 1, "#5e5080"); d.box(cx - 1, y - 5, 3, 4, "#1c1730"); d.box(cx - 8, y - 2, 17, 2, "#1c1730")
    red = .9 if missing and int(t * 5) % 2 else 0
    d.box(x + w - 12, y - 92, 7, 4, "#2a2036"); g.box(x + w - 11, y - 88, 5, 4, "#ff5a4a" if red else "#6a2430")
    return [Light(x + w / 2, y - 66, 92, "#63e8dc", .95), Light(x + w / 2, y - 24, 60, "#ffd9a8", .7), Light(x + w - 9, y - 86, 80, "#ff4030", red)]


def cab(d, g, x, y, body="#ffc23d", plate="TAXI", spin=0, right=True):
    """Side view, 58 long, wheels on y. Drawn on the glow layer so it shows in front of the lit doorway."""
    d = g; body = mix(body, "#1a1440", .1)
    dark, lite = mix(body, "#7a2a10", .35), mix(body, "#ffffff", .45)
    f = (lambda a, w: x + a) if right else (lambda a, w: x + 58 - a - w)
    b = lambda a, yy, w, h, c, to=d: to.box(f(a, w), y + yy, w, h, c)
    b(2, -16, 54, 11, body); b(0, -14, 58, 8, body); b(2, -16, 54, 1, lite); b(0, -7, 58, 3, dark)
    b(13, -25, 27, 10, body); b(11, -22, 31, 7, body); b(13, -25, 27, 1, lite)
    b(14, -23, 11, 7, "#23314f"); b(27, -23, 12, 7, "#23314f"); b(15, -22, 4, 2, "#7fa8d0"); b(28, -22, 4, 2, "#7fa8d0")
    for i in range(0, 42, 4): b(8 + i, -12, 2, 1, INK); b(10 + i, -11, 2, 1, INK)
    b(26, -15, 1, 8, dark); b(20, -9, 3, 1, dark)
    b(17, -31, 19, 7, "#30263c"); b(18, -30, 17, 5, "#ffe9a8", g)
    g.text(f(18, 17) + (0 if len(plate) == 4 else 1), y - 32, plate, c="#5a2418")
    b(55, -13, 3, 3, "#fff6c8", g); b(0, -13, 2, 3, "#ff5a4a", g)
    for wx in (12, 45):
        cx = f(wx, 1)
        d.disc(cx, y - 4, 5, "#15121f"); d.disc(cx, y - 4, 2, "#a6adc4"); a = spin
        d.dot(cx + round(math.cos(a) * 2), y - 4 + round(math.sin(a) * 2), "#3a3f58"); d.dot(cx - round(math.cos(a) * 2), y - 4 - round(math.sin(a) * 2), "#3a3f58")


def garage(d, g, x, y, w, t):
    bricks(d, x, y - 100, w, 100, "#8a5560")
    # Open door onto the street
    ox, oy, ow, oh = x + 6, y - 74, 74, 62
    d.box(ox - 3, oy - 9, ow + 6, 9, "#666d92"); 
    for i in range(0, ow + 6, 4): d.box(ox - 3 + i, oy - 8, 2, 7, "#7d84aa")
    g.shade(ox, oy, ow, oh, "#141a42", "#7a3b78")
    rng = random.Random(5); bx = 0
    while bx < ow:
        bw, bh = rng.randint(8, 14), rng.randint(20, 48); bw = min(bw, ow - bx)
        g.box(ox + bx, oy + oh - bh, bw, bh, "#232a5c")
        for wy in range(3, bh - 3, 4):
            for wx in range(2, bw - 2, 3):
                r = rng.random()
                if r > .5 and not (r > .93 and int(t * 2) % 4 == 0): g.box(ox + bx + wx, oy + oh - bh + wy, 1, 2, "#ffc56a" if r > .66 else "#6fd0e0")
        bx += bw + 1
    d.box(ox - 3, oy, 3, oh, "#4a4f6e"); d.box(ox + ow, oy, 3, oh, "#4a4f6e")
    d.box(x, y - 12, w, 12, "#4c5070"); d.box(x, y - 12, w, 1, "#8a90b5")
    for i in range(0, w - 8, 14): d.box(x + 4 + i, y - 6, 7, 1, "#e8c25a")
    # Notice board
    d.box(x + 88, y - 94, 50, 27, "#5e3b2e"); d.box(x + 90, y - 92, 46, 23, "#d9b98c")
    for i, (px, py, c) in enumerate(((92, -90, "#fff4dc"), (105, -89, "#ffd76a"), (119, -91, "#fff4dc"))):
        d.box(x + px, y + py, 11, 13, c)
        for k in range(4): d.box(x + px + 2, y + py + 3 + k * 2, 6 - k % 2 * 2, 1, "#8a6a5a")
        d.box(x + px + 5, y + py, 2, 2, "#d8504f")
    d.box(x + 92, y - 74, 34, 1, "#a5825a"); d.box(x + 98, y - 72, 22, 1, "#a5825a")
    # Tyres
    for k in range(3): d.box(x + w - 21, y - 18 - k * 6, 17, 5, "#221d2e"); d.box(x + w - 19, y - 17 - k * 6, 13, 1, "#4a4360")
    # The guard lets questions through and turns changes away.
    ok = t < 4
    u = t if ok else t - 4
    gate = x + 98
    stop = gate - 62
    lift = 0
    if ok:
        cx = -62 + (stop - x + 62) * (1 - (1 - min(1, u / 1.2)) ** 2) + max(0, u - 1.9) ** 2 * 60
        lift = max(0, min(1, (u - 1.2) / .5)) * (1 - max(0, min(1, (u - 3.4) / .4)))
        cab(d, g, x + round(cx), y - 5, spin=cx / 4)
    else:
        cx = -62 + (stop - x + 62) * (1 - (1 - min(1, u / 1.2)) ** 2) - max(0, u - 2.4) ** 2 * 60
        cab(d, g, x + round(cx), y - 5, "#c9485b", "DROP", cx / 4)
    red = not ok and 1.1 < u < 3.4
    d.box(gate, y - 32, 6, 30, "#30263c"); d.box(gate + 1, y - 32, 1, 30, "#6a5f86"); d.box(gate - 1, y - 38, 8, 7, "#1c1730")
    g.box(gate + 1, y - 37, 4, 4, "#ff5a4a" if red else "#6af0a8")
    a = lift * 1.25
    for i in range(0, 34, 1):
        px, py = gate - 1 - math.cos(a) * i, y - 27 - math.sin(a) * i
        d.box(px, py, 2, 3, "#fff0e0" if i // 6 % 2 else "#e0435c")
    if red and int(u * 5) % 2: g.text(gate - 4, y - 51, "NO!", "text", "#ff9a86")
    return [Light(ox + ow / 2, oy + 30, 74, "#c78adf", .85), Light(x + w / 2 + 34, y - 98, 100, "#ffc27a", .95), Light(gate + 3, y - 34, 40, "#ff4a3a" if red else "#5af0a0", .75)]


def lab(d, g, x, y, w, t):
    d.box(x, y - 100, w, 100, "#6d5a92")
    for j in range(0, 84, 9):
        for i in range(0, w, 12): d.box(x + i, y - 100 + j, 11, 8, "#7a66a2" if (i // 12 + j // 9) % 5 else "#8472ad")
    d.box(x, y - 14, w, 14, "#3d3560"); d.box(x, y - 15, w, 1, "#a18fc9")
    # Shelf of flasks
    d.box(x + 4, y - 74, 46, 3, "#b07a4c"); d.box(x + 4, y - 71, 46, 1, "#6a4230")
    for i, c in enumerate(("#6af0a8", "#ff8fb0", "#6fc8ff", "#ffd05a")):
        fx = x + 7 + i * 11
        g.box(fx + 3, y - 86, 2, 5, "#cfe6f2"); g.box(fx + 1, y - 81, 6, 1, "#cfe6f2"); g.box(fx, y - 80, 8, 6, c); g.box(fx + 1, y - 79, 2, 2, mix(c, "#ffffff", .6))
        k = (t * 1.5 + i * .7) % 2
        if k < 1.4: g.box(fx + 2 + i % 3, y - 82 - k * 9, 1, 1, c)
    # Chart
    d.box(x + w - 40, y - 94, 33, 25, "#efe6da"); d.box(x + w - 40, y - 95, 33, 1, "#6a4230")
    for i in range(5): d.box(x + w - 36 + i * 5, y - 73 - [6, 11, 8, 15, 12][i], 3, [6, 11, 8, 15, 12][i], ["#4a7ad0", "#e87a3a"][i % 2])
    # Table
    d.box(x + 6, y - 30, w - 44, 4, "#d6dcec"); d.box(x + 6, y - 26, w - 44, 1, "#8d95b5"); d.box(x + 10, y - 25, 4, 25, "#8d95b5"); d.box(x + w - 48, y - 25, 4, 25, "#8d95b5")
    # Balance
    phases = [(1, 1), (3, 1), (3, 3), (1, 3)]
    k = int(t // 2); now, old, u = phases[k], phases[k - 1], min(1, (t % 2) / .6)
    tilt = lambda p: max(-1, min(1, (p[1] - p[0]) / 2))
    a = (tilt(old) + (tilt(now) - tilt(old)) * u) * 7 + (math.sin(t * 9) * 1.2 * (1 - (t % 2) / 1.4) if t % 2 < 1.4 else 0)
    cx, top = x + 52, y - 76
    d.box(cx - 11, y - 34, 24, 4, "#b8782a"); d.box(cx - 11, y - 34, 24, 1, "#ffd98a"); d.box(cx - 1, top, 3, 43, "#d99a3a"); d.box(cx - 1, top, 1, 43, "#ffd98a"); d.disc(cx, top - 2, 3, "#ffcf66")
    for side, count, colors in ((-1, now[0], ("#4a8af0", "#8ab8ff")), (1, now[1], ("#f07a34", "#ffb07a"))):
        ex, ey = cx + side * 31, top + 2 + side * a
        d.line(cx, top + 2, ex, ey, "#ffcf66", 2)
        d.line(ex, ey, ex - 10, ey + 22, "#e9d3a4"); d.line(ex, ey, ex + 10, ey + 22, "#e9d3a4")
        d.box(ex - 13, ey + 22, 27, 2, "#ffcf66"); d.box(ex - 10, ey + 24, 21, 2, "#b8782a")
        for i in range(count):
            bx, by = ex - 11 + i * 8, ey + 14
            if i and t % 2 < .3 and phases[k - 1][0 if side < 0 else 1] < count: by -= (.3 - t % 2) * 40
            if count == 1: bx = ex - 3
            d.box(bx, by, 7, 8, colors[0]); d.box(bx, by, 7, 1, colors[1]); d.box(bx + 1, by + 3, 5, 1, colors[1]); d.box(bx + 1, by + 5, 3, 1, colors[1])
    person(d, x + w - 24, y - 2, shirt="#58c0a8", hair="#6a3a24", coat="#eef2fb", face="left", arm=2 if int(t * 2) % 4 == 1 else 0)
    d.box(x + w - 33, y - 25, 6, 1, "#23243a")
    return [Light(x + 28, y - 80, 62, "#8affc8", .7), Light(x + 62, y - 100, 118, "#ffe2b8", 1.05)]


def studio(d, g, x, y, w, t):
    d.box(x, y - 100, w, 100, "#4a3a86")
    for j in range(0, 60, 10):
        for i in range(0, w, 10):
            d.poly([(x + i, y - 100 + j + 9), (x + i + 4, y - 100 + j), (x + i + 9, y - 100 + j + 9)], "#5a489c"); d.line(x + i, y - 100 + j + 9, x + i + 4, y - 100 + j, "#6e5bb4")
    d.box(x, y - 40, w, 40, "#352a66"); d.box(x, y - 41, w, 1, "#8f7fd0"); d.box(x, y - 8, w, 8, "#4b3f7e")
    # Globe
    cx, cy, r = x + 38, y - 59, 27
    d.box(cx - 13, y - 14, 27, 6, "#a7692f"); d.box(cx - 13, y - 14, 27, 1, "#ffcf66"); d.box(cx - 2, y - 32, 5, 18, "#c8873f")
    spot = [(36, 139), (49, 2), (-23, -46), (28, 77)]
    turn = -t / LOOP * math.tau
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            q = dx * dx + dy * dy
            if q > (r + .3) ** 2: continue
            nx, ny, nz = dx / r, -dy / r, math.sqrt(max(0, 1 - q / r / r))
            nx, ny = nx * math.cos(.35) + ny * math.sin(.35), -nx * math.sin(.35) + ny * math.cos(.35)
            lat, lon = math.degrees(math.asin(max(-1, min(1, ny)))), (math.degrees(math.atan2(nx, nz) - turn) + 180) % 360 - 180
            land = any(((lat - a) / h) ** 2 + (((lon - b + 180) % 360 - 180) / v) ** 2 < 1 for a, b, h, v in LAND) or lat < -72
            lit = (-dx * .5 - dy * .6) / r + nz * .7 + (BAYER[(cy + dy) % 4, (cx + dx) % 4] - .5) * .22
            tone = 0 if lit > .75 else 1 if lit > .35 else 2 if lit > -.05 else 3
            g.dot(cx + dx, cy + dy, (("#b8f08a", "#62cf7a", "#2f9a78", "#1f5f6a") if land else ("#7fc4ff", "#3f86e8", "#2f58b8", "#25357e"))[tone])
    g.pen.arc((cx - r - 5, cy - r - 5, cx + r + 5, cy + r + 5), 70, 290, fill=rgb("#ffcf66"), width=2)
    for i, (lat, lon) in enumerate(spot):
        a = math.radians(lon) + turn
        nx, ny, nz = math.cos(math.radians(lat)) * math.sin(a), math.sin(math.radians(lat)), math.cos(math.radians(lat)) * math.cos(a)
        if nz < .2: continue
        px, py = nx * math.cos(-.35) + ny * math.sin(-.35), -nx * math.sin(-.35) + ny * math.cos(-.35)
        px, py = cx + px * r, cy - py * r
        g.box(px - 1, py - 1, 3, 3, "#ff5a6a"); k = (t * 1.25 + i * .3) % 1
        g.ring(px, py, 3 + k * 9, mix("#ffe9a8", "#5a489c", k))
    # On-air sign, records, mixing desk
    d.box(x + 80, y - 95, 48, 17, "#241c44"); lit = t % 4 > .25
    g.box(x + 82, y - 93, 44, 13, "#e0364c" if lit else "#5a2034"); g.text(x + 91, y - 91, "ON AIR", c="#fff1dc" if lit else "#a05a60")
    d.box(x + 78, y - 34, w - 84, 5, "#9a7fb8"); d.box(x + 78, y - 34, w - 84, 1, "#d2b8ea"); d.box(x + 81, y - 29, w - 90, 21, "#4e3d78")
    for i in range(9):
        h = 3 + abs(math.sin(t * math.tau / 4 * (1 + i % 3) + i * 1.3)) * 12
        for k in range(int(h / 2)): g.box(x + 84 + i * 5, y - 12 - k * 2, 4, 1, "#6af0a8" if k < 4 else "#ffd05a" if k < 6 else "#ff5a4a")
    d.box(x + 84, y - 38, 18, 4, "#241c44"); g.box(x + 86, y - 39, 14, 2, "#15121f"); g.box(x + 92 + int(t * 4) % 2, y - 39, 2, 1, "#ff8a5a")
    d.line(x + 108, y - 35, x + 114, y - 52, "#c9cfe4"); d.box(x + 110, y - 56, 5, 6, "#3a3f58"); d.box(x + 110, y - 55, 5, 1, "#8a90b5")
    beat = int(t * 2) % 2
    person(d, x + 124, y - 27 + beat, shirt="#2fb7a5", hair="#231a30", face="left", phones="#ffcf66", arm=1)
    d.box(x + 114, y - 34, w - 120, 5, "#9a7fb8"); d.box(x + 114, y - 34, w - 120, 1, "#d2b8ea"); d.box(x + 114, y - 29, w - 123, 21, "#4e3d78")
    for i in range(3):
        k = (t / 2 + i / 3) % 1
        nx = x + 100 + math.sin(k * 6 + i) * 4 - i * 6; ny = y - 44 - k * 30
        if k < .9: g.box(nx, ny, 2, 2, "#ffcf66"); g.box(nx + 2, ny - 5, 1, 6, "#ffcf66"); g.box(nx + 3, ny - 5, 2, 1, "#ffcf66")
    return [Light(cx, cy, 72, "#6fb0ff", .8), Light(x + 104, y - 86, 66, "#ff5a78", .85 if lit else .2), Light(x + 104, y - 24, 52, "#8affb8", .5), Light(x + 80, y - 104, 120, "#d6b8ff", .5)]


def lobby(d, g, x, y, w, t):
    d.box(x, y - 100, w, 100, "#a5604e"); d.box(x, y - 44, w, 44, "#6e3b3e"); d.box(x, y - 46, w, 2, "#e0a070")
    for i in range(6, w, 16): d.box(x + i, y - 40, 11, 26, "#7f474a"); d.box(x + i, y - 40, 11, 1, "#a5605c")
    d.box(x, y - 10, w, 10, "#50406e")
    for i in range(0, w, 12): d.box(x + i, y - 10, 6, 5, "#7a68a0"); d.box(x + i + 6, y - 5, 6, 5, "#7a68a0")
    # Post boxes
    d.box(x + 6, y - 90, 56, 40, "#5e3b2e"); 
    for i in range(12):
        bx, by = x + 9 + i % 4 * 13, y - 87 + i // 4 * 12
        d.box(bx, by, 11, 10, "#d9a24a"); d.box(bx, by, 11, 1, "#ffe0a0"); d.box(bx + 2, by + 4, 7, 1, "#7a4a24")
    k = t % 4
    if k > 1.2:
        drop = min(1, (k - 1.2) / .4)
        g.box(x + 38, y - 76 - (1 - drop) * 8, 7, 5, "#fff6e0"); g.box(x + 38, y - 76 - (1 - drop) * 8, 7, 1, "#e0435c")
        if k > 1.6 and int(k * 4) % 2: g.box(x + 46, y - 78, 3, 3, "#ff5a4a")
    # Trophy shelf, for the Amazon ML Challenge
    d.box(x + 72, y - 64, 32, 3, "#e0a070"); d.box(x + 72, y - 61, 32, 1, "#5e3b2e")
    tx = x + 80
    d.box(tx, y - 67, 14, 3, "#30263c"); d.box(tx + 5, y - 72, 4, 5, "#d99a3a"); d.box(tx + 1, y - 84, 12, 9, "#ffc23d"); d.box(tx + 3, y - 75, 8, 3, "#e0a030"); d.box(tx + 2, y - 83, 2, 6, "#fff0b0")
    d.box(tx - 2, y - 83, 3, 1, "#ffc23d"); d.box(tx - 2, y - 83, 1, 5, "#ffc23d"); d.box(tx - 1, y - 78, 2, 1, "#ffc23d"); d.box(tx + 13, y - 83, 3, 1, "#ffc23d"); d.box(tx + 15, y - 83, 1, 5, "#ffc23d"); d.box(tx + 13, y - 78, 2, 1, "#ffc23d")
    if t % 4 < .6: s = [1, 2, 3, 2, 1, 1][int(t % 4 * 10)]; g.box(tx + 3 - s, y - 82, s * 2 + 1, 1, "#ffffff"); g.box(tx + 3, y - 82 - s, 1, s * 2 + 1, "#ffffff")
    # Desk, lamp and Sujith waving
    person(d, x + 90, y - 9, shirt="#e07b39", face="left", phones="#2fb7a5", arm=[0, 3, 4, 3][int(t * 4) % 4] if t % 4 < 2 else 0)
    d.box(x + 62, y - 26, 46, 4, "#c8873f"); d.box(x + 62, y - 26, 46, 1, "#ffd98a"); d.box(x + 65, y - 22, 40, 14, "#8c5228"); d.box(x + 68, y - 19, 34, 8, "#a7692f")
    d.box(x + 68, y - 28, 6, 2, "#d99a3a"); d.box(x + 70, y - 29, 2, 1, "#ffe9a8")
    # Door
    d.box(x + 112, y - 74, 28, 64, "#3a2440"); g.shade(x + 115, y - 71, 22, 58, "#1a2050", "#5a3f8a")
    d.box(x + 125, y - 71, 2, 61, "#3a2440"); g.box(x + 117, y - 34, 6, 21, "#2a2a66"); g.box(x + 130, y - 46, 5, 33, "#2a2a66"); g.box(x + 131, y - 42, 1, 2, "#ffc56a"); g.box(x + 119, y - 29, 1, 2, "#ffc56a")
    d.box(x + 120, y - 82, 12, 6, "#30263c"); g.text(x + 118, y - 84, "OPEN", c="#6af0a8")
    cat(d, x + 24, y - 6, t, "#8d95b5")
    # Hanging lamp
    d.box(x + 54, y - 100, 1, 10, "#30263c"); d.poly([(x + 47, y - 85), (x + 51, y - 91), (x + 58, y - 91), (x + 62, y - 85)], "#30263c"); g.box(x + 50, y - 85, 9, 2, "#fff1c4")
    return [Light(x + 54, y - 84, 104, "#ffbe78", 1.15), Light(x + 126, y - 40, 40, "#7a8aff", .5)]
