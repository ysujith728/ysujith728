"""python encode.py <frames folder> <assets folder> [band ...]: turns rendered frames into animated WebP files."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from PIL import Image, ImageChops

def encode(job):
    folder, out = job
    frames, times = [], []
    # The turning globe changes everywhere at once, so it gets half the frames.
    step, quality = (2, 58) if folder.name.startswith("globeradio") else (1, 72)
    for file in sorted(folder.glob("[0-9]*.png"))[::step]:
        image = Image.open(file).convert("RGBA")
        if frames and not ImageChops.difference(frames[-1], image).getbbox(alpha_only=False):
            times[-1] += 50 * step
        else:
            frames.append(image); times.append(50 * step)
    target = out / f"{folder.name}.webp"
    frames[0].save(target, save_all=True, append_images=frames[1:], duration=times, loop=0, quality=quality, method=4, minimize_size=False, kmin=1000, kmax=1001)
    Image.open(folder / "still.png").convert("RGBA").save(out / f"{folder.name}-still.webp", quality=84, method=6)
    return f"{target.name} {target.stat().st_size // 1024} KB, {len(frames)} frames"

if __name__ == "__main__":
    root, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    folders = [f for f in sorted(root.iterdir()) if f.is_dir() and (not sys.argv[3:] or f.name.removesuffix("-narrow") in sys.argv[3:])]
    with ProcessPoolExecutor(5) as pool:
        for line in pool.map(encode, [(f, out) for f in folders]):
            print(line, flush=True)
