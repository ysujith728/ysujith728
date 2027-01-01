"""python build.py <assets folder> [scene ...]: renders the animated pictures for the README."""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from kit import FPS, LOOP
from scenes import ORDER, draw


def make(job):
    name, narrow, out = job
    size = 6 if narrow else 5
    grow = lambda image: image.resize((image.width * size, image.height * size), 0)
    frames, times = [], []
    for i in range(round(LOOP * FPS)):
        image = draw(name, narrow, i / FPS)
        if frames and image.tobytes() == frames[-1].tobytes():
            times[-1] += 1000 // FPS
        else:
            frames.append(image); times.append(1000 // FPS)
    file = out / f"{name}{'-narrow' if narrow else ''}.webp"
    frames = [grow(f) for f in frames]
    frames[0].save(file, save_all=True, append_images=frames[1:], duration=times, loop=0, lossless=True, quality=40, method=2, kmin=1000, kmax=1001)
    grow(draw(name, narrow, 2.6)).save(file.with_name(file.stem + "-still.webp"), lossless=True, method=6)
    return f"{file.name}: {file.stat().st_size // 1024} KB, {len(frames)} frames, {frames[0].size}"


if __name__ == "__main__":
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    names = sys.argv[2:] or [n for n in ORDER if n != "city"]
    with ProcessPoolExecutor(6) as pool:
        for line in pool.map(make, [(n, narrow, out) for n in names for narrow in (False, True)]):
            print(line, flush=True)
