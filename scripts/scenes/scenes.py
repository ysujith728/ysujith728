import math, random, sys
from pathlib import Path
from kit import *
import rooms

ROOMS = {
    "orbit-edge-x": dict(art=rooms.security, accent="#7ff0dc", wall="#1c2c3e", light=.34, title="Orbit-Edge X",
        body="Laptops watch camera feeds and share short text records instead of video. When someone leaves one camera and never reaches the next, it says where to look.",
        note="Team of four. I built the coordinator, arrival monitoring and the React dashboard.", action="View code"),
    "nyc-taxi-insight-agent": dict(art=rooms.garage, accent="#ffc23d", wall="#33222f", light=.34, title="NYC Taxi Insight Agent",
        body="Ask about New York taxi trips in plain English. An agent picks SQL, zone lookup, statistics or document search to answer.",
        note="Team of four. I built the agent, its API and the guard that limits SQL to read queries.", action="View code"),
    "sciverify": dict(art=rooms.lab, accent="#ff9fc0", wall="#2a2144", light=.4, title="SciVerify",
        body="Enter a biomedical claim and see whether the evidence supports it, contradicts it or is not enough to say.",
        note="Team of four. I built most of the React interface and the interactive evidence graph.", action="View code"),
    "globeradio": dict(art=rooms.studio, accent="#c3a6ff", wall="#1d1a40", light=.4, title="GlobeRadio",
        body="Spin a globe, pick a country and listen to its live radio stations.",
        note="Team project. I built the listening-session database model, its API and the tracking in the player.", action="View code"),
    "contact": dict(art=rooms.lobby, accent="#ffb060", wall="#38202c", light=.38, title="Come on in",
        body="I study Computer Science and Engineering at Amrita Vishwa Vidyapeetham, and placed in the top 500 of the Amazon ML Challenge 2026.",
        note="Open to work on AI agents, backends and open-source tools.", action="Email me"),
}
ORDER = ["hero", "orbit-edge-x", "nyc-taxi-insight-agent", "sciverify", "globeradio", "tools", "city", "contact"]
ART = 142


def room(name, narrow, t, cache={}):
    r = ROOMS[name]; i = ORDER.index(name)
    w = 180 if narrow else 320
    inner = w - 2 * WALL - SHAFT
    words = inner - 14 if narrow else inner - ART - 16
    body, note = wrap(r["body"], words), wrap(r["note"], words)
    title = wrap(r["title"], words, "title")
    tall = len(title) * 15 + len(body) * 9 + len(note) * 9 + 29
    h = 100 + tall + 12 + SLAB if narrow else max(100 + SLAB + 22, tall + SLAB + 26)
    flat, glow = Layer(w, h, False), Layer(w, h)
    flat.box(0, 0, w, h, r["wall"])
    left = i % 2 == 1  # the art swaps sides from floor to floor
    ax = WALL if narrow or left else WALL + inner - ART
    ay = 100 + 2 if narrow else h - SLAB
    if narrow:
        flat.box(WALL, ay, inner, 3, "#4a4f6e")
    else:
        flat.box(WALL, 0, inner, 22, mix(r["wall"], "#000000", .1))
    art, shine = Layer(w, h), Layer(w, h)
    lights = r["art"](art, shine, ax, ay, ART, t)
    crop = (ax, 0, ax + ART, ay)
    for source, target in ((art, flat), (shine, glow)):
        part = source.image.crop(crop); target.image.paste(part, crop[:2], part)
    if not narrow:  # ceiling beam and a post between the room and the words
        flat.box(WALL, 0, inner, h - SLAB - 100, mix(r["wall"], "#ffffff", .05)); 
        flat.box(ax - 1, h - SLAB - 102, ART + 2, 2, "#7d84aa")
        flat.box(ax + ART if left else ax - 3, 0, 3, h - SLAB, "#59608c"); flat.box(ax + ART if left else ax - 3, 0, 1, h - SLAB, "#8a90b5")
        for k in range(0, inner, 9): flat.box(WALL + k, 4, 5, 1, mix(r["wall"], "#ffffff", .14))
        flat.box(WALL, 10, inner, 3, "#4a4f6e"); flat.box(WALL, 10, inner, 1, "#7d84aa")
    shell(flat, w, h)
    lights = lights + shaft(flat, glow, w, h, t, i, len(ORDER) - 1)
    flat.box(0, h - SLAB, w - WALL - SHAFT, SLAB, "#4a4f6e"); shell_line = w - WALL - SHAFT
    flat.box(0, h - SLAB, shell_line, 1, "#8a90b5"); flat.box(0, h - 1, shell_line, 1, "#23264a")
    # Words
    tx = WALL + 8 if narrow else (ax + ART + 10 if left else WALL + 9)
    ty = ay + 8 if narrow else 17 + max(0, (h - SLAB - 17 - tall) // 2)
    for row in title: glow.text(tx, ty - 3, row, "title", r["accent"]); ty += 15
    ty += 3
    for row in body: glow.text(tx, ty, row, c=CREAM); ty += 9
    ty += 4
    for row in note: glow.text(tx, ty, row, c=SOFT); ty += 9
    ty += 5
    button(glow, tx, ty, r["action"], r["accent"])
    key = (name, narrow)
    field = np.full((h, w, 3), r["light"]) * np.array([.92, .96, 1.2])
    for l in lights:
        k = key + (round(l.x), round(l.y), l.reach, l.color, round(l.power, 2))
        if k not in cache: cache[k] = l.field(w, h)
        field = field + cache[k]
    return compose(flat, glow, field)


LETTERS = {
    "S": ["01111110", "11111111", "11100111", "11100000", "11111110", "01111111", "00000111", "11100111", "11111111", "01111110"],
    "U": ["11100111"] * 8 + ["11111111", "01111110"],
    "J": ["00111111", "00111111", "00001110", "00001110", "00001110", "00001110", "11101110", "11101110", "11111110", "01111100"],
    "I": ["11111111", "11111111", "00111100", "00111100", "00111100", "00111100", "00111100", "00111100", "11111111", "11111111"],
    "T": ["11111111", "11111111", "00111100", "00111100", "00111100", "00111100", "00111100", "00111100", "00111100", "00111100"],
    "H": ["11100111"] * 4 + ["11111111", "11111111"] + ["11100111"] * 4,
}


def hero(narrow, t, cache={}):
    w, h = (180, 212) if narrow else (320, 214)
    flat, glow = Layer(w, h, False), Layer(w, h)
    key = ("sky", narrow)
    if key not in cache:
        sky = Layer(w, h)
        sky.shade(0, 0, w, 78, "#0c1036", "#3b2a72", 10); sky.shade(0, 78, w, 62, "#3b2a72", "#f0705e", 12)
        rng = random.Random(9)
        for _ in range(70 if narrow else 120): sky.dot(rng.randrange(w), int(rng.random() ** 1.5 * 74), rng.choice(["#8f9be0", "#ffffff", "#5a62a8"]))
        sky.disc(w - 42, 24, 11, "#ffe9c4");
        sky.disc(w - 45, 21, 2, "#e8c79c"); sky.disc(w - 39, 27, 3, "#e8c79c"); sky.disc(w - 40, 19, 1, "#e8c79c")
        for layer, (color, lo, hi, base, seed) in enumerate((("#8a4478", 14, 34, 142, 3), ("#51336e", 22, 52, 146, 4), ("#2a2456", 14, 46, 156, 8))):
            r = random.Random(seed); x = -3
            while x < w:
                bw, bh = r.randint(9, 20), r.randint(lo, hi)
                mid = abs(x + bw / 2 - w / 2)
                if layer == 2: bh = r.randint(12, 26) if mid < w * .36 else bh
                sky.box(x, base - bh, bw, bh + 40, color)
                if r.random() > .6: sky.box(x + bw // 2, base - bh - 6, 1, 6, color)
                elif r.random() > .5: sky.box(x + 2, base - bh - 3, bw - 5, 3, color)
                for wy in range(3, bh + 6, 4):
                    for wx in range(2, bw - 2, 3):
                        q = r.random()
                        if q > (.78, .62, .45)[layer]: sky.box(x + wx, base - bh + wy, 1 if layer < 2 else 2, 2, ("#c9708a", "#ffb070", "#ffcf7a")[layer] if q < .93 else "#7fe0e8")
                x += bw + r.choice((0, 0, 1))
        cache[key] = sky
    glow.image.paste(cache[key].image)
    r = random.Random(21)
    for i in range(16 if narrow else 30):  # windows going on and off
        x, y, p = r.randrange(w), r.randrange(118, 150), r.randrange(8)
        if (int(t) + p) % 8 < 3: glow.box(x, y, 2, 2, "#ffe9a8")
    px = -20 + t / LOOP * (w + 60)
    glow.box(px, 15, 7, 1, "#c9cfe4"); glow.box(px + 2, 14, 2, 3, "#8a90b5")
    if int(t * 4) % 3 == 0: glow.box(px + 7, 15, 1, 1, "#ff5a4a")
    # Rooftop sign
    k = 3 if narrow else 4
    gap = 2 if narrow else 5
    lw, lh = 8 * k, 10 * k
    total = lw * 6 + gap * 5
    sx, sy = (w - total) // 2, 32 if narrow else 30
    base = sy + lh + (30 if narrow else 27)
    for x in range(sx + 4, sx + total, (total - 8) // 5):
        glow.line(x, sy + lh, x, base + 16, "#1a1638", 2)
    for i, x in enumerate(range(sx + 4, sx + total - 20, (total - 8) // 5)):
        step = (total - 8) // 5
        glow.line(x, sy + lh + 4, x + step, base + 14, "#1a1638"); glow.line(x + step, sy + lh + 4, x, base + 14, "#1a1638")
    glow.box(sx - 4, sy + lh + 2, total + 8, 2, "#1a1638")
    for i, letter in enumerate("SUJITH"):
        start = .25 + i * .16
        on = t > start and not (start < t < start + .3 and int(t * 10) % 2) and not (i == 3 and 5.0 < t < 5.4 and int(t * 10) % 2 == 0)
        ox = sx + i * (lw + gap)
        rows = LETTERS[letter]
        for j, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit == "1":
                    glow.box(ox + c * k + 3, sy + j * k + 3, k, k, "#5a1440" if on else "#15122e")
        for j, row in enumerate(rows):
            for c, bit in enumerate(row):
                if bit != "1": continue
                q = j / 9
                face = mix("#fff3c8", "#ffb347", q * 2) if q < .5 else mix("#ffb347", "#ff4f78", q * 2 - 1)
                glow.box(ox + c * k, sy + j * k, k, k, face if on else "#3a2a5c")
                if j == 0 or rows[j - 1][c] == "0": glow.box(ox + c * k, sy + j * k, k, 1, "#ffffff" if on else "#54407e")
                if c == 0 or row[c - 1] == "0": glow.box(ox + c * k, sy + j * k, 1, k, "#fff8e0" if on else "#54407e")
    # Lit board with the role
    if narrow:
        lines = ["Backends and", "AI software"]
    else:
        lines = ["I build backends and AI software"]
    bw = max(width(l, "title") for l in lines) + 14; bh = 15 * len(lines) + 5
    bx, by = (w - bw) // 2, sy + lh + 7
    glow.box(bx - 2, by - 2, bw + 4, bh + 4, "#1a1638"); glow.box(bx, by, bw, bh, "#2c1f56")
    for i, l in enumerate(lines): glow.text(bx + 7 + (bw - 14 - width(l, "title")) // 2, by - 1 + i * 15, l, "title", "#7ff0dc")
    n = (bw + bh) * 2 // 6
    for i in range(n):  # chasing bulbs
        p = i * 6; q = (i + int(t * 5)) % 3 == 0
        x, y = (p, 0) if p < bw else (bw, p - bw) if p < bw + bh else (2 * bw + bh - p, bh) if p < 2 * bw + bh else (0, 2 * (bw + bh) - p)
        glow.box(bx + x - 1, by + y - 1, 2, 2, "#ffe9a8" if q else "#a7692f")
    # Room: window frame, desk, screens, Sujith and the cat
    sill = h - 58
    room = Layer(w, h)
    shine = Layer(w, h)
    room.box(0, 0, w, 7, "#4a3a5e"); room.box(0, 7, w, 1, "#2a2040")
    for x in (WALL, w - WALL - 4): room.box(x, 0, 4, sill, "#6a5080"); room.box(x, 0, 1, sill, "#9a80b0")
    room.box(0, sill, w, h - sill, "#3d3158"); room.box(WALL, sill - 3, w - 2 * WALL, 4, "#9a80b0"); room.box(WALL, sill + 1, w - 2 * WALL, 2, "#2a2040")
    for x in range(WALL + 6, w - WALL, 24): room.box(x, sill + 8, 18, 40, "#453864")
    desk = h - 25
    cx = w // 2
    for side in (-1, 1):  # monitors
        mw, mh = (46, 30) if narrow else (62, 36)
        mx = cx + (side * (10 if narrow else 14)) - (mw if side < 0 else 0)
        room.box(mx + mw // 2 - 3, desk - 6, 6, 6, "#1c1730"); room.box(mx + mw // 2 - 9, desk - 1, 18, 1, "#1c1730")
        room.box(mx, desk - 6 - mh, mw, mh, "#1c1730"); shine.box(mx + 2, desk - 4 - mh, mw - 4, mh - 4, "#10233f")
        if side < 0:
            r = random.Random(2); rows = [(r.randrange(4) * 3, [r.randint(4, 13) for _ in range(r.randint(1, 3))]) for _ in range(20)]
            for j in range((mh - 6) // 3):
                ind, parts = rows[(j + int(t * 2.5)) % 20]; x = mx + 4 + ind
                for n_, p in enumerate(parts):
                    p = min(p, mx + mw - 4 - x)
                    if p > 0: shine.box(x, desk - 2 - mh + j * 3, p, 1, ["#ff8fb0", "#7ff0dc", "#ffcf7a", "#a7b1d6"][(n_ + j + int(t * 2.5)) % 4])
                    x += p + 2
        else:  # an agent choosing tools
            ax, ay = mx + 7, desk - 6 - mh // 2
            nodes = [(mx + mw - 15, desk - mh + 1), (mx + mw - 15, ay), (mx + mw - 15, desk - 14)]
            hot = int(t * 1.5) % 3
            for i, (nx, ny) in enumerate(nodes):
                shine.line(ax + 6, ay + 2, nx, ny + 2, "#ffcf7a" if i == hot else "#2f4478"); shine.box(nx, ny, 9, 5, ["#ff8fb0", "#7ff0dc", "#b8a0ff"][i] if i == hot else "#2f4478")
                if i == hot: q = t * 1.5 % 1; shine.box(ax + 6 + (nx - ax - 6) * q, ay + 1 + (ny - ay) * q, 2, 2, "#ffffff")
            shine.box(ax - 1, ay - 1, 8, 7, "#ffcf7a"); shine.box(ax + 1, ay + 1, 1, 2, INK); shine.box(ax + 4, ay + 1, 1, 2, INK)
    room.box(WALL, desk, w - 2 * WALL, 5, "#b8783c"); room.box(WALL, desk, w - 2 * WALL, 1, "#ffcf8a"); room.box(WALL, desk + 5, w - 2 * WALL, 1, "#6a4024")
    room.box(WALL, desk + 6, w - 2 * WALL, h - desk - 6, "#54305a")
    lx = WALL + (12 if narrow else 28)  # lamp
    room.box(lx - 5, desk - 2, 11, 2, "#d8504f"); room.line(lx, desk - 2, lx - 4, desk - 16, "#d8504f", 2); room.line(lx - 4, desk - 16, lx + 5, desk - 25, "#d8504f", 2)
    room.poly([(lx + 2, desk - 29), (lx + 9, desk - 25), (lx + 12, desk - 18), (lx + 2, desk - 20)], "#f0705e"); shine.box(lx + 4, desk - 20, 7, 2, "#fff3c8")
    if not narrow:
        bx_ = 62
        for i, (c, bw_) in enumerate((("#2fb7a5", 20), ("#ffcf7a", 17), ("#8a6ad0", 19))): room.box(bx_ + i, desk - 4 - i * 4, bw_, 4, c); room.box(bx_ + i + 2, desk - 3 - i * 4, bw_ - 5, 1, mix(c, "#ffffff", .5))
        gx = 246  # mug
        room.box(gx, desk - 9, 8, 9, "#eef2fb"); room.box(gx + 8, desk - 7, 2, 4, "#eef2fb"); room.box(gx, desk - 5, 8, 2, "#e0435c")
        for i in range(3):
            q = (t / 2 + i / 3) % 1; shine.box(gx + 3 + round(math.sin(q * 7 + i) * 2), desk - 12 - q * 12, 1, 2, mix("#c9cfe4", "#51336e", q))
        plant = 296
    else: plant = 0
    if plant:
        room.box(plant - 6, desk - 10, 12, 10, "#c96a4a"); room.box(plant - 7, desk - 11, 14, 2, "#e88a62")
        for a, l in ((-1.1, 17), (-.6, 22), (-.1, 25), (.45, 21), (1, 15)):
            ex, ey = plant + math.sin(a) * l, desk - 11 - math.cos(a) * l; room.line(plant, desk - 11, ex, ey, "#2fa37c", 2); room.box(ex - 1, ey - 1, 4, 4, "#6ad68f")
    cat(room, (w - 24) if narrow else 274, desk, t, left=True)
    bricks(room, 0, 0, WALL, h); bricks(room, w - WALL, 0, WALL, h)
    room.box(0, h - 2, w, 2, "#4a4f6e")
    lights = [Light(lx + 7, desk - 18, 70, "#ffb860", 1.1), Light(cx - 34, desk - 24, 60, "#6fb0ff", .75), Light(cx + 34, desk - 24, 60, "#7ff0dc", .7), Light(cx, sy + 20, 150, "#ff8a70", .35), Light(cx, h - 26, 34, "#cfe0ff", .75)]
    field = np.full((h, w, 3), .42) * np.array([.95, .92, 1.2])
    for i, l in enumerate(lights):
        if (narrow, i) not in cache: cache[(narrow, i)] = l.field(w, h)
        field = field + cache[(narrow, i)]
    lit = np.asarray(room.image, dtype=float); lit = np.concatenate([np.clip(lit[..., :3] * np.clip(field, 0, 1.4), 0, 255), lit[..., 3:]], 2).astype("uint8")
    glow.image.alpha_composite(Image.fromarray(lit)); glow.image.alpha_composite(shine.image)
    # The person sits in front of the screens.
    front = Layer(w, h); back_view(front, cx, h - 3, "#e07b39", tap=int(t * 5) % 2); front.box(cx - 14, h - 12, 28, 12, "#2c2440"); front.box(cx - 14, h - 12, 28, 1, "#6a5a90")
    f = np.asarray(front.image, dtype=float); f = np.concatenate([np.clip(f[..., :3] * np.clip(field, 0, 1.2), 0, 255), f[..., 3:]], 2).astype("uint8")
    glow.image.alpha_composite(Image.fromarray(f))
    return glow.image.convert("RGB")


SHELVES = [
    ("Languages", "Java-Dark Python-Dark C CPP TypeScript JavaScript Haskell-Dark Matlab-Dark Bash-Dark HTML CSS"),
    ("Backend", "Spring-Dark FastAPI NodeJS-Dark ExpressJS-Dark flask Prisma Hibernate-Dark GraphQL-Dark"),
    ("AI and machine learning", "langgraph langchain huggingface groq PyTorch-Dark TensorFlow-Dark ScikitLearn-Dark OpenCV-Dark pandas numpy streamlit"),
    ("Data", "PostgreSQL-Dark MySQL-Dark MongoDB SQLite Supabase-Dark Redis-Dark DynamoDB-Dark duckdb faiss"),
    ("Frontend", "React-Dark NextJS-Dark Vite-Dark TailwindCSS-Dark ThreeJS-Dark Redux framermotion shadcnui"),
    ("Cloud and systems", "Git Github-Dark GithubActions-Dark Docker AWS-Dark vercel render Linux-Dark Ubuntu-Dark Windows-Dark wireshark"),
    ("Workbench", "Arduino Figma-Dark Postman VSCode-Dark Idea-Dark Eclipse-Dark cursor"),
]
ICONS = {}


def tools(narrow, t, cache={}):
    w = 180 if narrow else 320
    inner = w - 2 * WALL - SHAFT
    per, pitch = (6, 23) if narrow else (11, 25)
    plan = []
    for name, icons in SHELVES:
        icons = icons.split()
        plan += [(name if k == 0 else None, icons[k:k + per]) for k in range(0, len(icons), per)]
    top, row = 34, 39 if not narrow else 37
    h = top + row * len(plan) + 6 + SLAB
    flat, glow = Layer(w, h, False), Layer(w, h)
    flat.box(0, 0, w, h, "#7a4a3c")
    for j in range(0, h, 9): flat.box(0, j, w, 1, "#5f382f"); [flat.box((j * 13 + k * 61) % w, j, 1, 9, "#5f382f") for k in range(6)]
    glow.text(WALL + 9, 8, "My tools", "title", "#ffcf7a")
    # String of bulbs
    x0, x1 = WALL + (70 if narrow else 84), w - WALL - SHAFT - 3
    n = 5 if narrow else 13
    lights = []
    for i in range(n * 8 + 1):
        u = i / (n * 8); y = 7 + 7 * math.sin((u * n / (2 if not narrow else 3) % 1) * math.pi); x = x0 + (x1 - x0) * u
        glow.dot(x, y, "#2a1a24")
        if i % 8 == 4: glow.box(x - 1, y + 1, 3, 3, ["#ffcf66", "#ff8a70", "#7ff0dc"][(i // 8 + int(t * 2)) % 3]); lights.append((x, y))
    icons = sum(([(j, i, icon) for i, icon in enumerate(row_)] for j, (_, row_) in enumerate(plan)), [])
    chosen = int(t / LOOP * 16) * 5 % len(icons)
    for j, (name, items) in enumerate(plan):
        y = top + j * row
        flat.box(WALL, y, inner, row - 9, "#4a2a2c"); flat.box(WALL, y, inner, 3, "#321a22")
        flat.box(WALL, y + row - 11, inner, 10, "#c8873f"); flat.box(WALL, y + row - 11, inner, 1, "#ffd98a"); flat.box(WALL, y + row - 2, inner, 1, "#7a4a24")
        if name:
            lw = width(name) + 8; glow.box(WALL + 5, y + row - 10, lw, 8, "#fff0d0"); glow.box(WALL + 5, y + row - 3, lw, 1, "#c9a070"); glow.text(WALL + 9, y + row - 11, name, c="#5a2a24")
        for i, icon in enumerate(items):
            if icon not in ICONS: ICONS[icon] = Image.open(HERE / "raster" / f"{icon}.png")
            x, iy = WALL + (3 if narrow else 6) + i * pitch, y + row - 11 - 22
            hop = icons[chosen] == (j, i, icon)
            glow.image.alpha_composite(ICONS[icon], (x, iy - (2 if hop else 0)))
            if hop: glow.pen.rectangle((x - 2, iy - 4, x + 23, iy + 21), outline=rgb("#ffe9a8"))
        if not narrow and len(items) < 9:  # something on the free end of the shelf
            fx, fy = WALL + inner - 30, y + row - 11
            if name == "Backend":
                flat.box(fx - 26, fy - 14, 24, 14, "#d8504f"); flat.box(fx - 26, fy - 14, 24, 2, "#ff8a7a"); flat.box(fx - 18, fy - 18, 8, 2, "#8a90b5"); flat.box(fx - 18, fy - 18, 1, 4, "#8a90b5"); flat.box(fx - 11, fy - 18, 1, 4, "#8a90b5"); flat.box(fx - 16, fy - 9, 4, 3, "#ffcf66")
            if name == "Frontend":
                for k, c in enumerate(("#ff8a70", "#ffcf66", "#7ff0dc", "#8a6ad0")): flat.box(fx - 24 + k * 8, fy - 9, 6, 9, "#c9cfe4"); flat.box(fx - 24 + k * 8, fy - 9, 6, 4, c)
            if name == "Workbench":
                cat(flat, fx + 4, fy, t, "#30263c", left=True); flat.box(fx - 44, fy - 6, 22, 6, "#6a7099"); flat.box(fx - 38, fy - 12, 14, 6, "#6a7099"); flat.box(fx - 32, fy - 15, 2, 4, "#c9cfe4")
    flat_shaft = shaft(flat, glow, w, h, t, ORDER.index("tools"), len(ORDER) - 1)
    shell(flat, w, h)
    if "f" + str(narrow) not in cache:
        f = np.full((h, w, 3), .62) * np.array([1.02, .95, .98])
        for x in range(WALL + 30, w - SHAFT, 74): f = f + Light(x, 14, 150, "#ffbe78", .42, 1.5).field(w, h)
        cache["f" + str(narrow)] = f
    field = cache["f" + str(narrow)]
    for l in flat_shaft: field = field + l.field(w, h)
    return compose(flat, glow, field)


def draw(name, narrow, t):
    return hero(narrow, t) if name == "hero" else tools(narrow, t) if name == "tools" else room(name, narrow, t)


if __name__ == "__main__":
    out = Path(sys.argv[1]); at = float(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    for narrow in (False, True):
        ims = [draw(n, narrow, at) for n in ORDER if n != "city"]
        k = 4
        s = Image.new("RGB", (ims[0].width * k, sum(i.height for i in ims) * k)); y = 0
        for i in ims: s.paste(i.resize((i.width * k, i.height * k), 0), (0, y)); y += i.height * k
        s.save(out / ("narrow.png" if narrow else "wide.png")); print(s.size)
