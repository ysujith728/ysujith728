"""python encode.py <frames folder> <assets folder> [panel ...]: turns rendered frames into animated WebP files.

Pillow's own animation encoder leaves out small changes, and over slow motion
those add up to visible smears. This one remembers how every block looked when it
was last sent and sends it again once it has drifted, so errors never build up.
"""
import io
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

FPS, BLOCK = 15, 16
#            quality, drift allowed on average, drift allowed at any one pixel
SETTINGS = {"hero": (46, 2.6, 30), "orbit-edge-x": (54, 1.8, 20), "nyc-taxi-insight-agent": (54, 1.8, 20), "light-up": (54, 1.8, 20), "path": (54, 1.8, 20), "globeradio": (40, 3.6, 38), "tools": (40, 3.4, 40), "contact": (56, 1.8, 20)}


def chunk(name, data):
    return name + struct.pack("<I", len(data)) + data + b"\0" * (len(data) & 1)


def picture(image, quality):
    """The image data chunks of a still WebP, ready to go inside an animation frame."""
    buffer = io.BytesIO()
    image.save(buffer, "WEBP", quality=quality, method=4, alpha_quality=100, exact=True)
    data, out, at = buffer.getvalue(), b"", 12
    while at < len(data):
        size = struct.unpack("<I", data[at + 4:at + 8])[0]
        end = at + 8 + size + (size & 1)
        if data[at:at + 4] in (b"ALPH", b"VP8 ", b"VP8L"):
            out += data[at:end]
        at = end
    return out


def u24(value):
    return struct.pack("<I", value)[:3]


def encode(job):
    folder, out = job
    files = sorted(folder.glob("[0-9]*.png"))
    quality, average, worst = SETTINGS[folder.name.removesuffix("-narrow")]
    first = Image.open(files[0]).convert("RGBA")
    w, h = first.size
    rows, cols = -(-h // BLOCK), -(-w // BLOCK)
    sent, body, waiting = None, [], 0
    for file in files:
        image = Image.open(file).convert("RGBA")
        now = np.asarray(image).astype(np.int16)
        if sent is None:
            body.append([0, 0, w, h, picture(image, 90), 1]); sent = now.copy(); plain = now[..., :3].mean((0, 1)).astype(np.uint8); continue
        drift = np.abs(now[..., :3] - sent[..., :3]).max(2)
        full = np.zeros((rows * BLOCK, cols * BLOCK), np.int16); full[:h, :w] = drift
        tiles = full.reshape(rows, BLOCK, cols, BLOCK)
        send = (tiles.mean((1, 3)) > average) | (tiles.max((1, 3)) > worst)
        if not send.any():
            body[-1][5] += 1; continue
        ys, xs = np.where(send)
        x0, y0, x1, y1 = xs.min() * BLOCK, ys.min() * BLOCK, min(w, (xs.max() + 1) * BLOCK), min(h, (ys.max() + 1) * BLOCK)
        mask = np.repeat(np.repeat(send, BLOCK, 0), BLOCK, 1)[:h, :w]
        # Keep true colours one block past each edge, so compression has nothing dark to bleed in.
        near = np.pad(send, 1)
        near = np.any([np.roll(near, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)[1:-1, 1:-1]
        ring = np.repeat(np.repeat(near, BLOCK, 0), BLOCK, 1)[:h, :w]
        patch = now.astype(np.uint8).copy()
        patch[..., :3] = np.where(ring[..., None], patch[..., :3], plain)
        patch[..., 3] = np.where(mask, patch[..., 3], 0)
        body.append([x0, y0, x1 - x0, y1 - y0, picture(Image.fromarray(patch[y0:y1, x0:x1]), quality), 1])
        sent[mask] = now[mask]
    data = chunk(b"VP8X", bytes([0b00010010, 0, 0, 0]) + u24(w - 1) + u24(h - 1)) + chunk(b"ANIM", struct.pack("<IH", 0, 0))
    shown = 0
    for i, (x, y, fw, fh, pixels, ticks) in enumerate(body):
        began = round(shown * 1000 / FPS); shown += ticks; lasts = round(shown * 1000 / FPS) - began
        flags = 0b10 if i == 0 else 0  # the first frame replaces everything, later ones are laid on top
        data += chunk(b"ANMF", u24(x // 2) + u24(y // 2) + u24(fw - 1) + u24(fh - 1) + u24(lasts) + bytes([flags]) + pixels)
    target = out / f"{folder.name}.webp"
    target.write_bytes(b"RIFF" + struct.pack("<I", len(data) + 4) + b"WEBP" + data)
    Image.open(folder / "still.png").convert("RGBA").save(out / f"{folder.name}-still.webp", quality=82, method=6)
    return f"{target.name}: {target.stat().st_size // 1024} KB, {len(body)} frames"


if __name__ == "__main__":
    root, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    jobs = [(f, out) for f in sorted(root.iterdir()) if f.is_dir() and (not sys.argv[3:] or f.name.removesuffix("-narrow") in sys.argv[3:])]
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(encode, jobs):
            print(line, flush=True)
