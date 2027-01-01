"""Turns letters and sprites into SVG paths for the contribution picture, so it needs no fonts when it runs."""
import json, math
from kit import *

def runs(image, pick=None):
    a, out = np.asarray(image.convert("RGBA")), {}
    for y in range(a.shape[0]):
        x = 0
        while x < a.shape[1]:
            c = tuple(a[y, x]); n = 1
            while x + n < a.shape[1] and tuple(a[y, x + n]) == c: n += 1
            if c[3]: out.setdefault("#%02x%02x%02x" % c[:3], []).append(f"M{x} {y}h{n}v1h-{n}z")
            x += n
    return {k: "".join(v) for k, v in out.items()}

art = {"glyphs": {}}
for font in ("big", "title", "text"):
    art["glyphs"][font] = {}
    for c in map(chr, range(32, 127)):
        l = Layer(40, 40); l.text(2, 0, c, font, "#ffffff"); p = runs(l.image)
        art["glyphs"][font][c] = [round(FONTS[font].getlength(c)), p.get("#ffffff", "")]
u = Layer(44, 20)
u.disc(21, 7, 6, "#7ff0dc"); u.box(14, 8, 15, 6, "#7ff0dc"); u.box(17, 3, 4, 2, "#e8fffa"); u.box(20, 5, 3, 4, "#1c4a52"); u.box(19, 9, 5, 2, "#1c4a52")
u.box(6, 9, 31, 2, "#e4e9fb"); u.box(3, 11, 37, 3, "#a7b1d6"); u.box(1, 13, 41, 2, "#6a7099"); u.box(8, 15, 27, 2, "#454b78"); u.box(16, 17, 11, 1, "#ff5a6a")
art["ufo"] = runs(u.image)
for i, (r, c) in enumerate(((4, (("#fff8e0", 4),)), (9, (("#ff8a3c", 9), ("#ffd05a", 7), ("#fff8e0", 4))), (12, (("#e0435c", 12), ("#ff8a3c", 10), ("#ffd05a", 6))), (13, (("#5a2a4e", 13), ("#e0435c", 9))))):
    l = Layer(40, 40)
    for color, q in c: l.disc(20, 20, q, color)
    rnd = np.random.default_rng(i + 3)
    if i > 1:  # break the fireball up
        px = l.image.load()
        for _ in range(26 if i == 2 else 60):
            x, y = rnd.integers(6, 34, 2)
            for a in range(3):
                for b in range(3): px[int(min(39, x + a)), int(min(39, y + b))] = (0, 0, 0, 0)
    art[f"boom{i}"] = runs(l.image)
l = Layer(30, 40); l.box(6, 2, 16, 28, "#a7692f"); l.box(7, 4, 14, 23, "#ffd98a"); l.box(7, 4, 14, 3, "#fff1c4"); cat(l, 15, 27, .5); l.box(6, 27, 16, 3, "#8c5228")
art["lift"] = runs(l.image)
json.dump(art, open(HERE.parent / "city_art.json", "w"), separators=(",", ":"))
