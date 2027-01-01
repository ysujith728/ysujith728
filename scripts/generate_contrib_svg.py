#!/usr/bin/env python3
"""A year of GitHub contributions, searched breadth first until it bursts.

Each tower is a day. A real breadth-first search starts at the best day and
spreads to neighbouring days. Every tower it reaches shatters, and the floor
keeps the colour of its distance from the start. Then the year is rebuilt.

Writes two animated SVGs, one for wide screens and one for phones. They use CSS
animation only, so they run inside a GitHub README, and they show the finished
year standing still when the visitor's system asks for reduced motion.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import os
import random
import sys
import urllib.error
import urllib.request
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


DEFAULT_USERNAME = "ysujith728"
DEFAULT_OUTPUT = Path("assets/contribution-animation.svg")

# Letter outlines, so the picture needs no fonts.
ART = json.loads((Path(__file__).parent / "lettering.json").read_text(encoding="utf-8"))

BACK = "#0a0c13"
# Roof, left and right face of a tower for each contribution level.
FACES = {
    1: ("#8fc6ff", "#2f86f0", "#1c56ad"),
    2: ("#8ff5e6", "#16c4b4", "#0c7f7c"),
    3: ("#fff0a6", "#ffcb33", "#c4871a"),
    4: ("#ffb3c8", "#ff4f83", "#b52560"),
}
SPECTRUM = [(106, 77, 255), (47, 155, 255), (22, 207, 192), (155, 224, 74), (255, 210, 63), (255, 130, 67), (255, 61, 119)]

@dataclass
class ContributionDay:
    date: dt.date
    count: int
    level: int
    col: int = 0
    row: int = 0


def fetch_via_graphql(username: str, token: str) -> Optional[List[ContributionDay]]:
    query = """
    query($login: String!) {
      user(login: $login) {
        contributionsCollection {
          contributionCalendar {
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "commit-city/2.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
        days: List[ContributionDay] = []
        for week in weeks:
            for item in week["contributionDays"]:
                days.append(
                    ContributionDay(
                        date=dt.date.fromisoformat(item["date"]),
                        count=int(item["contributionCount"]),
                        level=level_map.get(item["contributionLevel"], 0),
                    )
                )
        return days
    except (urllib.error.URLError, KeyError, ValueError, TypeError) as exc:
        print(f"[warn] GraphQL fetch failed, falling back to public API: {exc}", file=sys.stderr)
        return None


def fetch_via_public_api(username: str) -> List[ContributionDay]:
    url = f"https://github-contributions-api.jogruber.de/v4/{username}?y=last"
    req = urllib.request.Request(url, headers={"User-Agent": "commit-city/2.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [
        ContributionDay(
            date=dt.date.fromisoformat(item["date"]),
            count=int(item["count"]),
            level=int(item.get("level", 0)),
        )
        for item in data.get("contributions", [])
    ]


def assign_grid_coordinates(days: List[ContributionDay]) -> Tuple[List[ContributionDay], int]:
    if not days:
        return [], 0
    days = sorted(days, key=lambda d: d.date)
    first_date = days[0].date
    first_sunday_offset = (first_date.weekday() + 1) % 7
    grid_start = first_date - dt.timedelta(days=first_sunday_offset)

    max_col = 0
    for d in days:
        delta = (d.date - grid_start).days
        d.col = delta // 7
        d.row = delta % 7
        max_col = max(max_col, d.col)
    return days, max_col + 1


def normalize_levels(days: List[ContributionDay]) -> None:
    nonzero = sorted(d.count for d in days if d.count > 0)
    if not nonzero:
        return
    n = len(nonzero)
    q1 = nonzero[int(n * 0.42)]
    q2 = nonzero[int(n * 0.70)]
    q3 = nonzero[int(n * 0.89)]
    if q2 <= q1:
        q2 = q1 + 1
    if q3 <= q2:
        q3 = q2 + 1
    for d in days:
        if d.count <= 0:
            d.level = 0
        elif d.count <= q1:
            d.level = 1
        elif d.count <= q2:
            d.level = 2
        elif d.count <= q3:
            d.level = 3
        else:
            d.level = 4


def compute_stats(days: List[ContributionDay]) -> dict:
    total = sum(d.count for d in days)
    active_days = sum(1 for d in days if d.count > 0)
    longest = running = 0
    for d in days:
        if d.count > 0:
            running += 1
            longest = max(longest, running)
        else:
            running = 0
    current = 0
    for d in reversed(days):
        if d.count > 0:
            current += 1
        elif d == days[-1]:
            continue
        else:
            break
    max_day = max((d.count for d in days), default=0)
    peak_day_obj = max(days, key=lambda d: d.count) if days else None
    spires = sum(1 for d in days if d.level == 4)
    return {
        "total": total,
        "active_days": active_days,
        "longest_streak": longest,
        "current_streak": current,
        "max_day": max_day,
        "peak_date": peak_day_obj.date.strftime("%b %d") if peak_day_obj else "",
        "spires": spires,
    }


# One loop, in seconds.
LOOP = 16.0
GROW_FROM, GROW_TO = 0.3, 4.8
SEARCH, LONGEST = 7.0, 4.4
MOTTO, CLEAR = 12.2, 14.9


@dataclass
class Layout:
    width: int
    height: int
    weeks: int
    unit: float
    left: float
    tallest: float
    edge: int
    title: Tuple[int, int]
    note: Tuple[int, float]
    motto: int
    month: int


WIDE = Layout(1000, 690, 53, 16.3, 92, 250, 60, (84, 54), (122, 21.5), 290, 15)
NARROW = Layout(640, 770, 26, 20.6, 66, 220, 40, (78, 56), (122, 26), 366, 20)
TILT = math.radians(12)
FLATTEN = math.sin(0.8)


def n(value: float) -> str:
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def share(seconds: float) -> str:
    return f"{seconds / LOOP * 100:.2f}%"


def after(seconds: float) -> str:
    return f"animation-delay:{seconds:.2f}s"


def spectrum(k: float) -> str:
    x = min(.9999, max(0, k)) * (len(SPECTRUM) - 1)
    i = int(x)
    return "#" + "".join(f"{round(a + (b - a) * (x - i)):02x}" for a, b in zip(SPECTRUM[i], SPECTRUM[i + 1]))


class Lettering:
    """Draws words from outlines and remembers which letters were used."""

    def __init__(self) -> None:
        self.used = {}

    def width(self, words: str, size: float, face: str) -> float:
        return sum(ART[face][c][0] for c in words) * size / 1000

    def draw(self, x: float, y: float, words: str, size: float, face: str = "text", fill: str = "#fff", anchor: str = "start") -> str:
        x -= self.width(words, size, face) * {"start": 0, "middle": .5, "end": 1}[anchor]
        out, pen = [], 0
        for c in words:
            advance, shape = ART[face][c]
            if shape:
                key = f"{face}{ord(c)}"
                self.used[key] = shape
                out.append(f'<use href="#{key}" x="{pen}"/>')
            pen += advance
        return f'<g transform="translate({n(x)} {n(y)}) scale({size / 1000:.4f})" fill="{fill}">{"".join(out)}</g>'

    def wrap(self, words: str, size: float, face: str, room: float) -> List[str]:
        rows = [""]
        for word in words.split():
            longer = f"{rows[-1]} {word}".strip()
            if rows[-1] and self.width(longer, size, face) > room:
                rows.append(word)
            else:
                rows[-1] = longer
        return rows


def breadth_first(cells: Dict[Tuple[int, int], ContributionDay], start: Tuple[int, int]) -> Dict[Tuple[int, int], int]:
    """How many steps each day is from the start, moving one day or one week at a time."""
    steps = {start: 0}
    queue = deque([start])
    while queue:
        col, row = queue.popleft()
        for near in ((col + 1, row), (col - 1, row), (col, row + 1), (col, row - 1)):
            if near in cells and near not in steps:
                steps[near] = steps[(col, row)] + 1
                queue.append(near)
    return steps


def build_svg(days: List[ContributionDay], stats: dict, box: Layout) -> str:
    rng = random.Random(728)
    text = Lettering()
    w, h, u = box.width, box.height, box.unit
    wide = box is WIDE
    last = max(d.col for d in days)
    first = max(0, last - box.weeks + 1)
    cells = {(d.col - first, d.row): d for d in days if d.col >= first}
    cols = last - first + 1
    start = max(cells, key=lambda c: cells[c].count)
    best = cells[start]
    peak = max(1, best.count)
    steps = breadth_first(cells, start)
    furthest = max(1, max(steps.values()))
    pace = min(.16, LONGEST / furthest)

    week = (u * math.cos(TILT), u * math.sin(TILT) * FLATTEN)
    row = (-u * math.sin(TILT), u * math.cos(TILT) * FLATTEN)
    top = h - 66 - box.weeks * week[1] - 7 * row[1]

    def at(col: float, line: float) -> Tuple[float, float]:
        return box.left + col * week[0] + line * row[0], top + col * week[1] + line * row[1]

    def poly(points, fill: str, extra: str = "") -> str:
        return f'<path fill="{fill}"{extra} d="M{"L".join(f"{n(x)} {n(y)}" for x, y in points)}Z"/>'

    def lot(col: int, line: int, gap: float = .09) -> str:
        corners = [at(col + gap, line + gap), at(col + 1 - gap, line + gap), at(col + 1 - gap, line + 1 - gap), at(col + gap, line + 1 - gap)]
        return "M" + "L".join(f"{n(x)} {n(y)}" for x, y in corners) + "Z"

    # Floor
    pad, deep = .5, 12
    a, b, c, d = at(-pad, -pad), at(cols + pad, -pad), at(cols + pad, 7 + pad), at(-pad, 7 + pad)
    down = lambda p: (p[0], p[1] + deep)
    deck = poly([d, c, down(c), down(d)], "#232b45") + poly([c, b, down(b), down(c)], "#141a2d") + poly([a, b, c, d], "#151b2e")
    deck += f'<path fill="#232b44" d="{"".join(lot(*cell) for cell in cells)}"/>'
    rings: Dict[int, List[Tuple[int, int]]] = {}
    for cell, step in steps.items():
        rings.setdefault(step, []).append(cell)
    waves = ""
    for step, members in sorted(rings.items()):
        shape = "".join(lot(*cell, .05) for cell in members)
        when = SEARCH + step * pace
        waves += f'<path class="seen" style="{after(when)}" fill="{spectrum(1 - step / furthest)}" d="{shape}"/><path class="edge" style="{after(when)}" fill="#fff" d="{shape}"/>'

    # Towers. Those with a similar wait between rising and bursting share their keyframes.
    towers, shards, flashes, used = [], [], [], set()
    for (col, line), day in sorted(cells.items(), key=lambda item: at(*item[0])[1]):
        if day.count <= 0:
            continue
        big = (col, line) == start
        tall = 14 + (box.tallest - 14) * (day.count / peak) ** .55
        p1, p2, p3, p4 = at(col + .1, line + .1), at(col + .9, line + .1), at(col + .9, line + .9), at(col + .1, line + .9)
        up = lambda p: (p[0], p[1] - tall)
        roof, near, far = FACES[day.level]
        shape = poly([p4, p3, up(p3), up(p4)], near) + poly([p3, p2, up(p2), up(p3)], far) + poly([up(p1), up(p2), up(p3), up(p4)], roof)
        rise = GROW_FROM + (GROW_TO - GROW_FROM) * (col + line / 7) / cols
        hit = SEARCH + steps.get((col, line), furthest) * pace
        kind = max(0, int((hit - rise) / 1.5))
        used.add(kind)
        base = (p1[0] + p3[0]) / 2, (p1[1] + p3[1]) / 2
        origin = f"transform-origin:{n(base[0])}px {n(p3[1])}px"
        towers.append(f'<g class="hit h{kind}" style="{origin};{after(hit)}"><g class="up u{kind}" style="{origin};{after(rise)}">{shape}</g></g>')
        grow = 3.4 if big else .55 + day.level * .2
        flashes.append(f'<g transform="translate({n(base[0])} {n(base[1] - tall * .45)}) scale({grow:.2f})"><circle class="flash" style="{after(hit)}" r="40" fill="url(#hot)"/></g>')
        for _ in range(54 if big else 2 + day.level * 2):
            lift = rng.uniform(.1, 1) * tall
            angle, reach = rng.uniform(0, math.tau), rng.uniform(.2, 1) * (270 if big else 40 + tall * .6)
            low, high = box.left + 6, box.left + cols * week[0] - 10
            x = base[0] + math.cos(angle) * reach
            if not low < x < high:
                x = (low if x <= low else high) + rng.uniform(0, reach * .7) * (1 if x <= low else -1)
            x = min(high, max(low, x))
            y = top + 3.5 * row[1] + (x - box.left) * week[1] / week[0] + rng.uniform(-.46, .5) * 7 * row[1]
            size = rng.choice("sml" if day.level > 2 else "ssm")
            shards.append(
                f'<g transform="translate({n(base[0])} {n(base[1] - lift)})"><use href="#{size}{day.level}" class="fly{" far" if big else ""}" '
                f'style="--x:{n(x - base[0])}px;--y:{n(y - base[1] + lift)}px;--h:{n(-rng.uniform(.5, 1.1) * (190 if big else 36 + tall * .5))}px;--r:{rng.choice((-1, 1)) * rng.randint(200, 640)}deg;{after(hit)}"/></g>'
            )

    keys = ""
    for kind in sorted(used):  # sink out of sight after bursting, then wait to rise again
        sink = (kind + 1) * 1.5 + .25
        back = (1.75 + LOOP - (kind + 1) * 1.5) / 2
        keys += f"@keyframes u{kind}{{0%{{transform:scaleY(0);animation-timing-function:ease-out}}1.8%{{transform:scaleY(1.14)}}2.8%{{transform:scaleY(.96)}}3.7%,{share(sink)}{{transform:none}}{share(sink + .02)},100%{{transform:scaleY(0)}}}}"
        keys += f"@keyframes h{kind}{{0%{{transform:none;opacity:1}}.5%{{transform:scale(1.3,.85);opacity:1}}1.4%{{transform:scale(1.7,0);opacity:0}}{share(back)}{{transform:none;opacity:0}}{share(back + .02)},100%{{transform:none;opacity:1}}}}"

    months, previous = "", -999.0
    for (col, line), day in sorted(cells.items()):
        if line == 0 and day.date.day <= 7:
            x, y = at(col + .5, 7 + pad)
            if x - previous > box.month * 2.7:
                months += text.draw(x, y + deep + box.month * 1.25, day.date.strftime("%b"), box.month, fill="#8a95b3", anchor="middle")
                previous = x

    copy = text.draw(box.edge, box.title[0], f"{stats['total']:,} contributions", box.title[1], "title")
    run = f"{stats['longest_streak']} day" + ("" if stats["longest_streak"] == 1 else "s")
    note = f"Watch a breadth-first search start at my best day, {best.count} on {best.date.day} {best.date.strftime('%B')}, and burst every day it reaches. My longest streak was {run}."
    if not best.count:
        note = "A quiet year so far."
    if not wide:
        note += " This shows the last six months."
    for i, words in enumerate(text.wrap(note, box.note[1], "text", 780 if wide else w - 2 * box.edge)):
        copy += text.draw(box.edge, box.note[0] + i * box.note[1] * 1.42, words, box.note[1], fill="#b9c2d9")

    motto = "Ship. Break. Rebuild."
    size = min(92.0, (w - 2 * box.edge) / text.width(motto, 1, "title"))
    slogan = text.draw(w / 2, box.motto, motto, size, "title", anchor="middle")
    sx, sy = at(start[0] + .5, start[1] + .5)

    cubes = ""
    for level, (roof, near, far) in FACES.items():
        for name, k in (("s", 2.6), ("m", 4.1), ("l", 6)):
            cubes += (
                f'<g id="{name}{level}"><path fill="{roof}" d="M0 {n(-k)}L{n(k)} {n(-k * .4)}L0 {n(k * .2)}L{n(-k)} {n(-k * .4)}Z"/>'
                f'<path fill="{near}" d="M{n(-k)} {n(-k * .4)}L0 {n(k * .2)}V{n(k * 1.3)}L{n(-k)} {n(k * .7)}Z"/>'
                f'<path fill="{far}" d="M{n(k)} {n(-k * .4)}L0 {n(k * .2)}V{n(k * 1.3)}L{n(k)} {n(k * .7)}Z"/></g>'
            )

    def flight(name: str, seconds: float) -> str:
        path = "".join(
            f"{seconds * s / LOOP * 100:.2f}%{{opacity:1;transform:translate(calc(var(--x)*{s:.2f}),calc(var(--y)*{s:.2f} + var(--h)*{4 * s * (1 - s):.2f})) rotate(calc(var(--r)*{s:.2f}))}}"
            for s in (.001, .12, .25, .38, .5, .62, .75, .88, 1)
        )
        end = "transform:translate(var(--x),var(--y)) rotate(var(--r))"
        return f"@keyframes {name}{{0%{{opacity:0}}{path}50%{{opacity:1;{end}}}50.1%,100%{{opacity:0;{end}}}}}"

    names = "".join(f".u{k}{{animation-name:u{k}}}.h{k}{{animation-name:h{k}}}" for k in sorted(used))
    style = f"""
.fly,.flash,.seen,.edge,.ring,.motto{{opacity:0}}
@media (prefers-reduced-motion:no-preference){{
.up,.hit,.fly,.flash,.seen,.edge,.ring,.motto,.rubble,.floor,.deck{{animation:{LOOP:g}s linear infinite both}}{names}
.fly{{animation-name:fly}}.far{{animation-name:far}}.flash{{animation-name:flash}}.seen{{animation-name:seen}}.edge{{animation-name:edge}}.ring{{animation-name:ring;transform-origin:{n(sx)}px {n(sy)}px}}
.motto{{animation-name:motto;transform-origin:{w / 2:g}px {box.motto - size * .3:.0f}px}}.rubble{{animation-name:rubble}}.floor{{animation-name:rubble}}.deck{{animation-name:jolt}}
}}
{keys}{flight("fly", 1.1)}{flight("far", 1.8)}
@keyframes flash{{0%{{opacity:0;transform:scale(.2)}}.02%{{opacity:1;transform:scale(.2);animation-timing-function:ease-out}}.9%{{opacity:1;transform:scale(1.1)}}3.4%,100%{{opacity:0;transform:scale(.8)}}}}
@keyframes seen{{0%{{opacity:0}}.3%{{opacity:1}}6%{{opacity:.78}}50%{{opacity:.78}}50.1%,100%{{opacity:0}}}}
@keyframes edge{{0%{{opacity:0}}.1%{{opacity:1}}1.9%,100%{{opacity:0}}}}
@keyframes ring{{0%{{opacity:0;transform:scale(.03)}}.02%{{opacity:1;transform:scale(.03);animation-timing-function:cubic-bezier(.1,.7,.4,1)}}8%,100%{{opacity:0;transform:none}}}}
@keyframes rubble{{0%,{share(SEARCH - .15)}{{opacity:0}}{share(SEARCH - .1)},{share(CLEAR)}{{opacity:1}}{share(CLEAR + .6)},100%{{opacity:0}}}}
@keyframes motto{{0%,{share(MOTTO)}{{opacity:0;transform:scale(1.25);animation-timing-function:cubic-bezier(.2,.9,.3,1)}}{share(MOTTO + .5)},{share(CLEAR - .1)}{{opacity:1;transform:none}}{share(CLEAR + .3)},100%{{opacity:0;transform:none}}}}
@keyframes jolt{{0%,{share(SEARCH)}{{transform:none}}{share(SEARCH + .05)}{{transform:translate(-8px,6px)}}{share(SEARCH + .12)}{{transform:translate(7px,-5px)}}{share(SEARCH + .2)}{{transform:translate(-4px,3px)}}{share(SEARCH + .32)},100%{{transform:none}}}}
"""
    style = "".join(line.strip() for line in style.splitlines())
    letters = "".join(f'<path id="{key}" d="{shape}"/>' for key, shape in text.used.items())
    rings_svg = "".join(f'<ellipse class="ring" style="{after(SEARCH + i * .16)}" cx="{n(sx)}" cy="{n(sy)}" rx="{r}" ry="{r * .6:.0f}" stroke="{color}" stroke-width="{s}"/>' for i, (r, color, s) in enumerate(((w * .62, "#ffffff", 4), (w * .46, "#ff5c8a", 7), (w * .3, "#ffd23f", 4))))
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">
<title id="t">{stats['total']:,} GitHub contributions in the last year, one tower for each day</title>
<defs>{letters}{cubes}<radialGradient id="hot"><stop stop-color="#fff"/><stop offset=".3" stop-color="#ffe89a"/><stop offset=".62" stop-color="#ff8243" stop-opacity=".75"/><stop offset="1" stop-color="#ff3d77" stop-opacity="0"/></radialGradient></defs>
<style>{style}</style><rect width="{w}" height="{h}" fill="{BACK}"/>{copy}
<g class="deck">{deck}{months}<g class="floor">{waves}</g>{"".join(towers)}<g class="rubble">{"".join(shards)}</g></g>
<g fill="none">{rings_svg}</g>{"".join(flashes)}<g class="motto">{slogan}</g></svg>
"""


def main() -> int:
    username = os.environ.get("GITHUB_USERNAME", DEFAULT_USERNAME).strip() or DEFAULT_USERNAME
    output = Path(os.environ.get("OUTPUT_PATH", str(DEFAULT_OUTPUT)))
    token = os.environ.get("GITHUB_TOKEN", "").strip()

    days = fetch_via_graphql(username, token) if token else None
    if not days:
        days = fetch_via_public_api(username)
    if not days:
        print("[error] No contribution data, so the pictures were left as they are.", file=sys.stderr)
        return 1

    days, _ = assign_grid_coordinates(days)
    normalize_levels(days)
    stats = compute_stats(days)
    output.parent.mkdir(parents=True, exist_ok=True)
    for path, box in ((output, WIDE), (output.with_name(f"{output.stem}-narrow{output.suffix}"), NARROW)):
        path.write_text(build_svg(days, stats, box), encoding="utf-8", newline="\n")
        print(f"[ok] {path} ({path.stat().st_size / 1024:.0f} KB), {stats['total']} contributions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
