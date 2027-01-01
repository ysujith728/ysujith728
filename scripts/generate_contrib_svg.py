#!/usr/bin/env python3
"""A year of GitHub contributions, smashed by a marble and rebuilt.

Each tower is a day. A marble drops out of the glass tube that runs down the
README, bounces through the year and shatters the towers around each landing.
Its highest bounce is saved for the best day. Then it rolls into the next tube
and the year is rebuilt.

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
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple


DEFAULT_USERNAME = "ysujith728"
DEFAULT_OUTPUT = Path("assets/contribution-animation.svg")

# Letter outlines, so the picture needs no fonts.
ART = json.loads((Path(__file__).parent / "lettering.json").read_text(encoding="utf-8"))

BACK = "#0b0d16"
# Roof, left and right face of a tower for each contribution level.
FACES = {
    1: ("#8fc6ff", "#2f86f0", "#1c56ad"),
    2: ("#8ff5e6", "#16c4b4", "#0c7f7c"),
    3: ("#fff0a6", "#ffcb33", "#c4871a"),
    4: ("#ffb3c8", "#ff4f83", "#b52560"),
}
SPECTRUM = [(122, 77, 255), (47, 143, 255), (18, 207, 196), (142, 224, 74), (255, 210, 63), (255, 130, 67), (255, 61, 119)]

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
GROW_FROM, GROW_TO = 0.3, 4.6
DROP, LAND = 6.2, 6.75
MOTTO, CLEAR = 12.7, 15.0


@dataclass
class Layout:
    width: int
    height: int
    weeks: int
    unit: float
    left: float
    below: int           # space under the deck for the way out
    tallest: float
    enter: Tuple[Tuple[int, int], ...]  # where the tube comes in, ending at the nozzle
    leave: int           # where the tube goes out
    title: Tuple[int, int, int]
    note: Tuple[int, float]
    room: int
    motto: int
    month: int
    tube: int


# The tube has to meet the panels above and below: see scripts/scenes/plan.ts.
WIDE = Layout(1000, 800, 53, 16.0, 108, 150, 240, ((500, -20), (500, 52), (124, 52), (124, 214)), 872, (196, 142, 56), (180, 21.5), 720, 330, 15, 24)
NARROW = Layout(640, 900, 26, 19.6, 70, 150, 210, ((46, -20), (46, 200), (46, 330)), 520, (96, 84, 54), (126, 25.5), 500, 440, 19, 22)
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


def rounded(points, radius: float) -> str:
    """Straight runs joined by round corners."""
    path = f"M{n(points[0][0])} {n(points[0][1])}"
    for before, corner, following in zip(points, points[1:], points[2:]):
        def cut(p):
            length = math.hypot(p[0] - corner[0], p[1] - corner[1]) or 1
            k = min(radius, length / 2) / length
            return corner[0] + (p[0] - corner[0]) * k, corner[1] + (p[1] - corner[1]) * k
        a, b = cut(before), cut(following)
        path += f"L{n(a[0])} {n(a[1])}Q{n(corner[0])} {n(corner[1])} {n(b[0])} {n(b[1])}"
    return path + f"L{n(points[-1][0])} {n(points[-1][1])}"


def shade(color: str, k: float) -> str:
    """Towards the background for k below 1, towards white above it."""
    parts = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    base = [int(BACK[i:i + 2], 16) for i in (1, 3, 5)]
    mixed = [b + (c - b) * k if k <= 1 else c + (255 - c) * (k - 1) for c, b in zip(parts, base)]
    return "#" + "".join(f"{round(v):02x}" for v in mixed)


def glass(path: str, hue: float, width: float) -> str:
    """The tube, drawn flat to match the 3D one in the panels above and below."""
    color = spectrum(hue)
    stroke = lambda w, c, more="": f'<path d="{path}" stroke="{c}" stroke-width="{n(w)}"{more}/>'
    return (
        f'<g fill="none">{stroke(width + 4, "#000", ' opacity=".34" transform="translate(13 12)" filter="url(#soft)"')}{stroke(width, shade(color, .52))}{stroke(width * .84, shade(color, .66))}{stroke(width * .62, shade(color, .76))}'
        f'{stroke(width * .36, shade(color, .88))}<path d="{path}" stroke="#fff" stroke-width="{n(width * .16)}" opacity=".13" transform="translate({n(-width * .18)} {n(-width * .14)})"/></g>'
    )


def collar(x: float, y: float, r: float) -> str:
    return f'<ellipse cx="{n(x)}" cy="{n(y)}" rx="{n(r)}" ry="{n(r * .36)}" fill="none" stroke="#8d98bd" stroke-width="5.5"/><ellipse cx="{n(x)}" cy="{n(y - .8)}" rx="{n(r)}" ry="{n(r * .36)}" fill="none" stroke="#bcc6e4" stroke-width="1.8"/>'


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
    week = (u * math.cos(TILT), u * math.sin(TILT) * FLATTEN)
    row = (-u * math.sin(TILT), u * math.cos(TILT) * FLATTEN)
    top = h - box.below - box.weeks * week[1] - 7 * row[1]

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

    # Where the marble lands: the tallest day in each stretch of the year, in order.
    active = sorted(c for c in cells if cells[c].count > 0)
    stretches = min(9 if wide else 7, max(1, len(active)))
    stops = []
    for i in range(stretches):
        group = active[len(active) * i // stretches:len(active) * (i + 1) // stretches]
        if group:
            stops.append(start if start in group else max(group, key=lambda c: cells[c].count))
    stops = sorted(set(stops)) or [(cols // 2, 3)]
    gaps = [LAND - DROP if i == 0 else (.95 if stop == start else .46) for i, stop in enumerate(stops)]
    times, clock = [], DROP
    for gap in gaps:
        clock += gap
        times.append(clock)
    spare = (MOTTO - .9 - LAND) / max(.01, times[-1] - LAND) if times[-1] > MOTTO - .9 else 1
    times = [LAND + (t - LAND) * spare for t in times]

    def struck(col: int, line: int) -> float:
        """When the blast from the nearest landing gets here."""
        i = min(range(len(stops)), key=lambda k: abs(stops[k][0] - col) + abs(stops[k][1] - line) * .15)
        return times[i] + .035 * math.hypot(stops[i][0] - col, stops[i][1] - line)

    waves = ""
    for col in range(cols):
        for half in (range(0, 4), range(4, 7)):
            members = [(col, line) for line in half if (col, line) in cells]
            if members:
                shape = "".join(lot(*cell, .05) for cell in members)
                when = struck(col, members[len(members) // 2][1])
                waves += f'<path class="seen" style="{after(when)}" fill="{spectrum(col / cols)}" d="{shape}"/><path class="edge" style="{after(when)}" fill="#fff" d="{shape}"/>'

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
        hit = struck(col, line)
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

    copy = text.draw(box.title[0], box.title[1], f"{stats['total']:,} contributions", box.title[2], "title")
    run = f"{stats['longest_streak']} day" + ("" if stats["longest_streak"] == 1 else "s")
    note = f"One marble, one year of work. My best day was {best.count}, on {best.date.day} {best.date.strftime('%B')}, and my longest streak was {run}."
    if not best.count:
        note = "A quiet year so far."
    if not wide:
        note += " This shows the last six months."
    for i, words in enumerate(text.wrap(note, box.note[1], "text", box.room)):
        copy += text.draw(box.title[0] + 1, box.note[0] + i * box.note[1] * 1.42, words, box.note[1], fill="#b9c2d9")

    motto = "Ship. Break. Rebuild."
    size = min(92.0, (w - (120 if wide else 90)) / text.width(motto, 1, "title"))
    slogan = text.draw(w / 2, box.motto, motto, size, "title", anchor="middle")

    # The marble's flight, sampled finely enough to look smooth.
    spots = [at(c + .5, l + .5) for c, l in stops]
    nozzle = box.enter[-1]
    exit_y = h - 78
    frames = [(DROP - .02, nozzle[0], nozzle[1] - 30)]
    previous, before = (nozzle[0], nozzle[1]), DROP
    for spot, when, stop in zip(spots, times, stops):
        high = 0 if before == DROP else (250 if stop == start else 96 + abs(spot[0] - previous[0]) * .3)
        high = min(high, max(40, min(previous[1], spot[1]) - 190))
        for k in range(1, 11):
            s = k / 10
            fall = s * s if before == DROP else s
            frames.append((before + (when - before) * s, previous[0] + (spot[0] - previous[0]) * s, previous[1] + (spot[1] - previous[1]) * fall - 4 * high * s * (1 - s)))
        previous, before = spot, when
    for k in range(1, 11):  # one last hop into the funnel
        s = k / 10
        frames.append((before + .62 * s, previous[0] + (box.leave - previous[0]) * s, previous[1] + (exit_y - previous[1]) * s - 4 * 74 * s * (1 - s)))
    gone = before + .62
    frames.append((gone + .3, box.leave, h + 30))
    spin = "".join(f"{share(t)}{{transform:translate({n(x)}px,{n(y)}px)}}" for t, x, y in frames)
    marble = (
        "".join(f'<circle class="ball" style="{after(.028 * k)}" r="{n(box.tube * .56 * (1 - k * .11))}" fill="#7f95e6" opacity="{.3 - k * .042:.2f}"/>' for k in range(6, 0, -1))
        + f'<g class="ball"><circle r="{n(box.tube * 1.3)}" fill="url(#halo)"/><circle r="{n(box.tube * .58)}" fill="url(#pearl)"/></g>'
    )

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

    jolts = "".join(f"{share(t)}{{transform:none}}{share(t + .05)}{{transform:translate({-b}px,{b}px)}}{share(t + .12)}{{transform:translate({b}px,{-b * .6:.0f}px)}}{share(t + .2)}{{transform:none}}" for t, stop in zip(times, stops) for b in ((9,) if stop == start else (3,)))
    names = "".join(f".u{k}{{animation-name:u{k}}}.h{k}{{animation-name:h{k}}}" for k in sorted(used))
    style = f"""
.fly,.flash,.seen,.edge,.ring,.motto,.ball{{opacity:0}}
@media (prefers-reduced-motion:no-preference){{
.up,.hit,.fly,.flash,.seen,.edge,.ring,.motto,.rubble,.floor,.deck,.ball{{animation:{LOOP:g}s linear infinite both}}{names}
.fly{{animation-name:fly}}.far{{animation-name:far}}.flash{{animation-name:flash}}.seen{{animation-name:seen}}.edge{{animation-name:edge}}.ring{{animation-name:ring}}.ball{{animation-name:ball,show}}
.motto{{animation-name:motto;transform-origin:{w / 2:g}px {box.motto - size * .3:.0f}px}}.rubble{{animation-name:rubble}}.floor{{animation-name:rubble}}.deck{{animation-name:jolt}}
}}
{keys}{flight("fly", 1.1)}{flight("far", 1.8)}
@keyframes flash{{0%{{opacity:0;transform:scale(.2)}}.02%{{opacity:1;transform:scale(.2);animation-timing-function:ease-out}}.9%{{opacity:1;transform:scale(1.1)}}3.4%,100%{{opacity:0;transform:scale(.8)}}}}
@keyframes seen{{0%{{opacity:0}}.3%{{opacity:1}}6%{{opacity:.78}}50%{{opacity:.78}}50.1%,100%{{opacity:0}}}}
@keyframes edge{{0%{{opacity:0}}.1%{{opacity:.45}}1.9%,100%{{opacity:0}}}}
@keyframes ring{{0%{{opacity:0;transform:scale(.03)}}.02%{{opacity:1;transform:scale(.03);animation-timing-function:cubic-bezier(.1,.7,.4,1)}}8%,100%{{opacity:0;transform:none}}}}
@keyframes ball{{0%{{transform:translate({nozzle[0]}px,{nozzle[1] - 30}px)}}{spin}100%{{transform:translate({box.leave}px,{h + 30}px)}}}}
@keyframes show{{0%,{share(DROP - .03)}{{opacity:0}}{share(DROP)},{share(gone + .25)}{{opacity:1}}{share(gone + .3)},100%{{opacity:0}}}}
@keyframes rubble{{0%,{share(LAND - .15)}{{opacity:0}}{share(LAND - .1)},{share(CLEAR)}{{opacity:1}}{share(CLEAR + .6)},100%{{opacity:0}}}}
@keyframes motto{{0%,{share(MOTTO)}{{opacity:0;transform:scale(1.25);animation-timing-function:cubic-bezier(.2,.9,.3,1)}}{share(MOTTO + .5)},{share(CLEAR - .1)}{{opacity:1;transform:none}}{share(CLEAR + .3)},100%{{opacity:0;transform:none}}}}
@keyframes jolt{{0%{{transform:none}}{jolts}100%{{transform:none}}}}
"""
    style = "".join(line.strip() for line in style.splitlines())
    letters = "".join(f'<path id="{key}" d="{shape}"/>' for key, shape in text.used.items())
    rings_svg = "".join(
        f'<ellipse class="ring" style="{after(t)};transform-origin:{n(x)}px {n(y)}px" cx="{n(x)}" cy="{n(y)}" rx="{r}" ry="{r * .6:.0f}" stroke="{spectrum(stop[0] / cols)}" stroke-width="{4 if stop != start else 7}"/>'
        for (x, y), t, stop in zip(spots, times, stops) for r in ((96,) if stop != start else (w * .3, w * .5))
    )
    way_in = glass(rounded(box.enter, 62 if wide else 20), .1, box.tube) + collar(nozzle[0], nozzle[1], box.tube * .72) + collar(box.enter[0][0], 14, box.tube * .64)
    way_out = glass(f"M{box.leave} {exit_y + 22}V{h + 20}", .03, box.tube) + collar(box.leave, h - 14, box.tube * .64)
    cup = box.tube * 1.9
    tone = spectrum(.03)
    funnel_back = f'<ellipse cx="{box.leave}" cy="{exit_y}" rx="{n(cup)}" ry="{n(cup * .36)}" fill="{shade(tone, .22)}" stroke="{shade(tone, .8)}" stroke-width="3"/>'
    funnel = (
        f'<path d="M{n(box.leave - cup)} {exit_y}A{n(cup)} {n(cup * .36)} 0 0 0 {n(box.leave + cup)} {exit_y}L{n(box.leave + box.tube / 2)} {exit_y + 30}H{n(box.leave - box.tube / 2)}Z" fill="url(#cup)"/>'
        f'<path d="M{n(box.leave - cup)} {exit_y}A{n(cup)} {n(cup * .36)} 0 0 0 {n(box.leave + cup)} {exit_y}" fill="none" stroke="#bcc6e4" stroke-width="3"/>'
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">
<title id="t">{stats['total']:,} GitHub contributions in the last year, one tower for each day</title>
<defs>{letters}{cubes}<radialGradient id="hot"><stop stop-color="#ffe2b0" stop-opacity=".85"/><stop offset=".35" stop-color="#ffbe6b" stop-opacity=".6"/><stop offset=".68" stop-color="#ff8243" stop-opacity=".28"/><stop offset="1" stop-color="#ff3d77" stop-opacity="0"/></radialGradient>
<radialGradient id="pearl" cx=".36" cy=".32" r=".75"><stop stop-color="#e9eeff"/><stop offset=".5" stop-color="#b7c5fb"/><stop offset="1" stop-color="#6f86dd"/></radialGradient><radialGradient id="halo"><stop stop-color="#8fa6f5" stop-opacity=".22"/><stop offset="1" stop-color="#6f8cff" stop-opacity="0"/></radialGradient>
<linearGradient id="cup"><stop stop-color="{shade(tone, 1.15)}"/><stop offset=".35" stop-color="{shade(tone, .85)}"/><stop offset="1" stop-color="{shade(tone, .4)}"/></linearGradient><filter id="soft" x="-40%" y="-10%" width="180%" height="120%"><feGaussianBlur stdDeviation="6"/></filter></defs>
<style>{style}</style><rect width="{w}" height="{h}" fill="{BACK}"/>{way_out}{funnel_back}{copy}
<g class="deck">{deck}{months}<g class="floor">{waves}</g>{"".join(towers)}<g class="rubble">{"".join(shards)}</g></g>
<g fill="none">{rings_svg}</g>{"".join(flashes)}{marble}{funnel}{way_in}<g class="motto">{slogan}</g></svg>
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
