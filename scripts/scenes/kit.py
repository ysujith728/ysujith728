"""A small pixel-art engine: draw flat colours, light the room, then add things that glow."""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).parent
FPS, LOOP = 10, 8.0
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
FONTS = {"big": ("jersey-20", 34), "title": ("jersey-10", 56 / 3), "text": ("tiny5", 8)}
FONTS = {k: ImageFont.truetype(str(HERE / "fonts" / f"{n}.ttf"), z) for k, (n, z) in FONTS.items()}
CREAM, SOFT, INK = "#ffeccb", "#a7b1d6", "#0b0e1f"


def rgb(c):
    return tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) if isinstance(c, str) else c


def mix(a, b, k):
    a, b = rgb(a), rgb(b)
    return tuple(round(x + (y - x) * k) for x, y in zip(a, b))


class Layer:
    def __init__(self, w, h, clear=True):
        self.image = Image.new("RGBA", (w, h), (0, 0, 0, 0 if clear else 255))
        self.pen = ImageDraw.Draw(self.image)
        self.pen.fontmode = "1"

    def copy(self):
        other = Layer(1, 1)
        other.image = self.image.copy()
        other.pen = ImageDraw.Draw(other.image)
        other.pen.fontmode = "1"
        return other

    def box(self, x, y, w, h, c):
        if w > 0 and h > 0:
            self.pen.rectangle((round(x), round(y), round(x) + round(w) - 1, round(y) + round(h) - 1), fill=rgb(c))

    def dot(self, x, y, c):
        self.pen.point((round(x), round(y)), fill=rgb(c))

    def line(self, x0, y0, x1, y1, c, w=1):
        self.pen.line((round(x0), round(y0), round(x1), round(y1)), fill=rgb(c), width=w)

    def poly(self, points, c):
        self.pen.polygon([(round(x), round(y)) for x, y in points], fill=rgb(c))

    def disc(self, x, y, r, c):
        for dy in range(-int(r), int(r) + 1):
            half = int(math.sqrt(max(0, (r + .3) ** 2 - dy * dy)))
            self.box(x - half, y + dy, half * 2 + 1, 1, c)

    def ring(self, x, y, r, c, squash=1.0):
        steps = max(12, int(r * 8))
        for i in range(steps):
            a = i * math.tau / steps
            self.dot(x + math.cos(a) * r, y + math.sin(a) * r * squash, c)

    def art(self, x, y, rows, colors):
        for j, row in enumerate(rows):
            for i, key in enumerate(row):
                if key in colors:
                    self.dot(x + i, y + j, colors[key])

    def text(self, x, y, words, font="text", c=CREAM):
        self.pen.text((x, y), words, font=FONTS[font], fill=rgb(c))

    def shade(self, x, y, w, h, top, bottom, bands=9):
        """Vertical dithered gradient."""
        for j in range(h):
            k = j / max(1, h - 1) * bands
            for i in range(w):
                self.dot(x + i, y + j, mix(top, bottom, min(1, (int(k + BAYER[(y + j) % 4, (x + i) % 4])) / bands)))


def width(words, font="text"):
    return round(FONTS[font].getlength(words))


def wrap(words, room, font="text"):
    rows = [""]
    for word in words.split():
        longer = f"{rows[-1]} {word}".strip()
        if rows[-1] and width(longer, font) > room:
            rows.append(word)
        else:
            rows[-1] = longer
    return rows


class Light:
    def __init__(self, x, y, reach, color, power=1.0, squash=1.0):
        self.x, self.y, self.reach, self.color, self.power, self.squash = x, y, reach, color, power, squash

    def field(self, w, h):
        yy, xx = np.mgrid[0:h, 0:w]
        far = np.sqrt((xx - self.x) ** 2 + ((yy - self.y) / self.squash) ** 2) / self.reach
        glow = np.clip(1 - far, 0, 1) ** 1.3
        steps = 7
        glow = np.floor(glow * steps + np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w] * .999) / steps
        return glow[..., None] * np.array(rgb(self.color)) / 255 * self.power


def compose(flat, glow, light):
    base = np.asarray(flat.image, dtype=float)[..., :3] * np.clip(light, 0, 1.45)
    top = np.asarray(glow.image, dtype=float)
    alpha = top[..., 3:] / 255
    out = np.clip(base * (1 - alpha) + top[..., :3] * alpha, 0, 255)
    return Image.fromarray(out.astype("uint8"))


# People and animals -------------------------------------------------------

def person(d, x, y, shirt="#d8504f", hair="#2a1c2b", skin="#e2a27c", face="right", step=0, coat=None, phones=None, arm=0, trousers="#2f3a66"):
    """Stands with its feet at y. About 14 wide and 29 tall."""
    flip = -1 if face == "left" else 1
    fx = lambda a, w: x + a if flip > 0 else x - a - w
    dark = mix(shirt, "#000000", .28)
    swing = [0, 2, 0, -2][step % 4]
    for off, c in ((-swing, mix(trousers, "#000000", .25)), (swing, trousers)):
        d.box(fx(-2 + off, 4), y - 8, 4, 6, c)
        d.box(fx(-2 + off, 5), y - 2, 5, 2, "#17131f")
    bob = 1 if step % 2 else 0
    y -= bob
    d.box(fx(-5, 10), y - 18, 10, 11, coat or shirt)
    d.box(fx(-5, 2), y - 18, 2, 11, mix(coat, "#000000", .2) if coat else dark)
    if coat:
        d.box(fx(1, 3), y - 18, 3, 6, shirt)
        d.box(fx(-5, 10), y - 7, 10, 2, coat)
    d.box(fx(-1, 3), y - 16 - arm, 3, 7, mix(coat or shirt, "#000000", .14))
    d.box(fx(-1 + (3 if arm else 0), 3), y - 10 - arm * 2, 3, 2, skin)
    d.box(fx(-5, 11), y - 28, 11, 10, skin)
    d.box(fx(-6, 11), y - 30, 11, 4, hair)
    d.box(fx(-6, 4), y - 28, 4, 8, hair)
    d.box(fx(3, 1), y - 24, 1, 3, "#1a1420")
    d.box(fx(-2, 2), y - 24, 2, 3, mix(skin, "#8a3a3a", .3))
    if phones:
        d.box(fx(-3, 8), y - 31, 8, 2, phones)
        d.box(fx(-3, 4), y - 26, 4, 5, phones)
        d.box(fx(-2, 2), y - 25, 2, 3, mix(phones, "#ffffff", .5))


def back_view(d, x, y, shirt, hair="#4a3046", phones="#2fb7a5", tap=0):
    """Someone seen from behind at a desk. y is the seat."""
    dark = mix(shirt, "#000000", .3)
    d.poly([(x - 13, y), (x - 12, y - 13), (x - 7, y - 17), (x + 7, y - 17), (x + 12, y - 13), (x + 13, y)], shirt)
    d.box(x - 1, y - 14, 2, 14, dark)
    d.box(x - 15, y - 9 - tap, 4, 8, dark)
    d.box(x + 11, y - 9 - (1 - tap), 4, 8, dark)
    d.box(x - 6, y - 19, 12, 4, dark)
    d.box(x - 3, y - 20, 6, 3, "#c98c6a")
    d.box(x - 7, y - 33, 14, 14, hair)
    d.box(x - 8, y - 30, 16, 9, hair)
    d.box(x - 5, y - 34, 10, 1, hair)
    d.box(x - 5, y - 32, 5, 2, mix(hair, "#ffffff", .16))
    d.box(x - 8, y - 35, 16, 2, phones)
    d.box(x - 10, y - 34, 3, 5, phones)
    d.box(x + 7, y - 34, 3, 5, phones)
    d.box(x - 11, y - 30, 4, 8, mix(phones, "#000000", .25))
    d.box(x + 7, y - 30, 4, 8, mix(phones, "#000000", .25))


def cat(d, x, y, t, c="#e89a4a", left=False):
    """Sits with its paws at y."""
    f = -1 if left else 1
    dark = mix(c, "#5a1f1f", .35)
    b = lambda a, yy, w, h, k: d.box(x + a if f > 0 else x - a - w, yy, w, h, k)
    sway = round(math.sin(t * math.tau / 2) * 2)
    b(-11, y - 2, 6, 2, dark); b(-12, y - 5 - abs(sway), 2, 4 + abs(sway), dark); b(-12 + sway, y - 7 - abs(sway), 2, 3, dark)
    b(-6, y - 9, 10, 9, c); b(-6, y - 9, 3, 9, dark); b(2, y - 4, 2, 4, mix(c, "#ffffff", .3))
    b(-1, y - 16, 10, 8, c); b(-1, y - 18, 3, 3, c); b(6, y - 18, 3, 3, c); b(0, y - 17, 1, 1, "#e9a0a0"); b(7, y - 17, 1, 1, "#e9a0a0")
    if t % 4 > .2:
        b(2, y - 13, 1, 2, "#1a1420"); b(6, y - 13, 1, 2, "#1a1420")
    else:
        b(2, y - 12, 1, 1, "#1a1420"); b(6, y - 12, 1, 1, "#1a1420")
    b(4, y - 11, 1, 1, "#d8605a"); b(3, y - 14, 1, 2, dark); b(5, y - 14, 1, 2, dark)


# The building ----------------------------------------------------------------

WALL, SLAB, SHAFT = 8, 7, 21


def bricks(d, x, y, w, h, c="#6b3a45"):
    d.box(x, y, w, h, mix(c, "#000000", .45))
    for j in range(0, h, 4):
        shift = 4 if j // 4 % 2 else 0
        for i in range(-shift, w, 8):
            x0, x1 = max(0, i), min(w, i + 7)
            d.box(x + x0, y + j, x1 - x0, min(3, h - j), mix(c, "#ffd0a0" if (i * 7 + j * 3) % 5 == 0 else "#000000", .13 if (i * 7 + j * 3) % 5 == 0 else ((i + j * 5) % 3) * .06))


def shell(d, w, h, slab=True):
    bricks(d, 0, 0, WALL, h)
    bricks(d, w - WALL, 0, WALL, h)
    if slab:
        d.box(0, h - SLAB, w, SLAB, "#4a4f6e")
        d.box(0, h - SLAB, w, 1, "#8a90b5")
        d.box(0, h - 1, w, 1, "#23264a")
        for x in range(6, w, 22):
            d.box(x, h - 4, 2, 2, "#2b2f55")


def shaft(d, glow, w, h, t, floor, floors, slab=True):
    """The lift. Every room uses the same clock, so the cat rides from top to bottom."""
    x = w - WALL - SHAFT
    d.box(x, 0, SHAFT, h, "#1a1f3f")
    d.box(x, 0, 2, h, "#59608c"); d.box(x + SHAFT - 1, 0, 1, h, "#59608c")
    for y in range(3, h, 8):
        d.box(x + 4, y, 1, 4, "#2c3362"); d.box(x + SHAFT - 4, y, 1, 4, "#2c3362")
    down = t < LOOP / 2
    place = (t / (LOOP / 2)) if down else (2 - t / (LOOP / 2))
    y = round((place * (floors + .4) - floor - .2) * h)
    cx = x + 3
    if y > 0:
        d.box(x + SHAFT // 2, 0, 1, max(0, min(h, y)), "#767da8")
    elif y + 28 < 0:
        pass
    if -30 < y < h:
        d.box(cx, y, 16, 28, "#c8873f"); glow.box(cx + 1, y + 2, 14, 23, "#ffd98a"); glow.box(cx + 1, y + 2, 14, 3, "#fff1c4")
        cat(glow, cx + 9, y + 25, t); glow.box(cx, y + 25, 16, 3, "#8c5228"); glow.box(cx, y, 16, 2, "#a7692f")
        if slab:
            glow.box(cx, h - SLAB, 16, 0, "#000000")
        return [Light(cx + 8, y + 14, 34, "#ffb860", .8)]
    return []


def button(d, x, y, words, c, ink=INK):
    w = width(words) + 11
    d.box(x + 1, y, w - 2, 13, c); d.box(x, y + 1, w, 11, c)
    d.box(x + 1, y + 11, w - 2, 2, mix(c, "#000000", .35)); d.box(x + 1, y, w - 2, 1, mix(c, "#ffffff", .5))
    d.text(x + 6, y + 1, words, c=ink)
    return w
