#!/usr/bin/env python3
"""Commit City: a year of GitHub contributions as a pixel-art arcade game.

Each week is a building and each day with contributions is one of its floors.
The city goes up, a saucer blows it apart, and it goes up again. Writes two
animated SVGs, one for wide screens and one for phones. They use CSS animation
only, so they run inside a GitHub README, and they show the finished city
standing still when the visitor's system asks for reduced motion.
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

# Pixel letters and sprites, already turned into SVG paths.
ART = json.loads((Path(__file__).parent / "city_art.json").read_text(encoding="utf-8"))

# Wall, lit edge, shaded edge and window colour for each contribution level.
FLOORS = {
    1: ("#5a58d6", "#8f8cff", "#3a3796", "#b9c4ff"),
    2: ("#2f8fe0", "#7fd0ff", "#1f5fa8", "#d6f4ff"),
    3: ("#26bfa0", "#86f5d8", "#157a74", "#e2fff2"),
    4: ("#ffb52e", "#fff0a8", "#c8702a", "#fff8e0"),
}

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
BUILD_FROM, BUILD_TO = 0.4, 4.6
SAUCER_IN, STRIKE_FROM, STRIKE_TO = 6.3, 6.9, 10.9
BEAM, FINALE = 11.7, 12.3
MOTTO, SWEEP = 13.2, 15.4
FALL = 0.45
DOWN = 12.2  # a building sinks out of sight this long after it starts to rise


@dataclass
class Layout:
    width: int
    weeks: int
    screen: Tuple[int, int, int, int]  # x, y, width, height
    height: int
    tallest: int


WIDE = Layout(320, 53, (13, 34, 273, 150), 222, 92)
NARROW = Layout(180, 26, (12, 58, 135, 150), 250, 92)
WALL, SHAFT, SLAB = 8, 21, 7


def n(value: float) -> str:
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def share(seconds: float) -> str:
    return f"{seconds / LOOP * 100:.2f}%"


class Letters:
    """Draws words from pixel letters and remembers which were used."""

    def __init__(self) -> None:
        self.used = {}

    def width(self, words: str, font: str) -> int:
        return sum(ART["glyphs"][font][c][0] for c in words)

    def draw(self, x: float, y: float, words: str, font: str = "text", fill: str = "#ffeccb") -> str:
        out, pen = [], 0
        for c in words:
            advance, shape = ART["glyphs"][font][c]
            if shape:
                key = f"{font[:2]}{ord(c)}"
                self.used[key] = shape
                out.append(f'<use href="#{key}" x="{pen}"/>')
            pen += advance
        return f'<g transform="translate({round(x) - 2} {round(y)})" fill="{fill}">{"".join(out)}</g>'


def sprite(name: str) -> str:
    return "".join(f'<path fill="{color}" d="{shape}"/>' for color, shape in ART[name].items())


def block(x: float, y: float, w: float, h: float, fill: str, extra: str = "") -> str:
    return f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="{fill}"{extra}/>'


def cells(items: List[Tuple[float, float, float, float]], fill: str, extra: str = "") -> str:
    return f'<path fill="{fill}"{extra} d="' + "".join(f"M{n(x)} {n(y)}h{n(w)}v{n(h)}h{n(-w)}z" for x, y, w, h in items) + '"/>'


def after(seconds: float) -> str:
    return f"animation-delay:{seconds:.2f}s"


def build_svg(days: List[ContributionDay], stats: dict, box: Layout) -> str:
    rng = random.Random(728)
    text = Letters()
    w, h = box.width, box.height
    sx, sy, sw, sh = box.screen
    ground = sy + sh - 13
    last = max(d.col for d in days)
    first = max(0, last - box.weeks + 1)
    pitch = 5
    left = sx + (sw - (last - first + 1) * pitch) // 2 + 1

    weeks = {}
    for day in days:
        if day.col >= first and day.count > 0:
            weeks.setdefault(day.col - first, []).append(day)
    peak = max((d.count for d in days), default=1) or 1
    raw = {c: [3 + 60 * (d.count / peak) ** 0.62 for d in sorted(week, key=lambda d: d.date)] for c, week in weeks.items()}
    fit = min(1.0, box.tallest / max((sum(v) for v in raw.values()), default=1))
    boss = max(weeks, key=lambda c: max(d.count for d in weeks[c]), default=None)

    # Room: brick walls, the lift shaft, floor and the arcade cabinet
    right = w - WALL - SHAFT
    brick = []
    for x in (0, w - WALL):
        for y in range(0, h, 4):
            brick += [(x, y, 3, 3), (x + 4, y, 4, 3)] if y // 4 % 2 else [(x, y, 7, 3)]
    room = [
        block(0, 0, w, h, "#17122b"),
        cells([(x, y, 11, 8) for y in range(0, h, 9) for x in range(WALL - (6 if y // 9 % 2 else 0), right, 12)], "#1c1735"),
        block(0, 0, WALL, h, "#1f1019"), block(w - WALL, 0, WALL, h, "#1f1019"), cells(brick, "#34191f"),
        block(right, 0, SHAFT, h, "#0d1023"), block(right, 0, 2, h, "#2b2f4a"), block(w - WALL - 1, 0, 1, h, "#2b2f4a"),
        cells([(x, y, 1, 4) for y in range(3, h, 8) for x in (right + 4, w - WALL - 4)], "#1b1f40"),
        block(right + 10, 0, 1, h, "#3c4166"),
        f'<svg x="{right}" y="0" width="{SHAFT}" height="{h}"><g class="lift"><g transform="translate(-3 0)">{sprite("lift")}</g></g></svg>',
        block(sx - 5, 0, sw + 9, h - SLAB, "#2c1f56"), block(sx - 5, 0, 1, h - SLAB, "#5e4a9c"), block(sx + sw + 3, 0, 1, h - SLAB, "#1a1238"),
        block(sx - 3, 3, sw + 5, sy - 8, "#3b1450"), block(sx - 3, 3, sw + 5, 1, "#ff8fb0"), block(sx - 3, sy - 6, sw + 5, 1, "#ff8fb0"),
        block(sx - 2, sy - 2, sw + 4, sh + 4, "#0a0717"),
    ]
    count = f"{stats['total']:,} contributions in a year"
    room.append(text.draw(sx + 3, 6, "Commit City", "title", "#ffcf7a"))
    if box is WIDE:
        room.append(text.draw(sx + sw - text.width(count, "text") - 4, 11, count))
    else:
        room.append(text.draw(sx + 3, 25, count))
        room.append(text.draw(sx + 3, 35, "The last six months", fill="#c9a4e6"))
    bulbs = [(x, y, 2, 2) for x in range(sx, sx + sw, 8) for y in (2, sy - 7)]
    room += [cells(bulbs[0::2], "#ffe9a8", ' class="blink"'), cells(bulbs[1::2], "#ffe9a8", ' class="blink late"')]
    deck = sy + sh + 4
    room += [
        block(sx - 5, deck, sw + 9, 4, "#6a5aa8"), block(sx - 5, deck, sw + 9, 1, "#a08fe0"), block(sx - 5, deck + 4, sw + 9, 1, "#1a1238"),
        block(sx + 12, deck - 3, 3, 9, "#a7b1d6"), block(sx + 10, deck - 7, 7, 6, "#e0435c"), block(sx + 11, deck - 6, 2, 2, "#ffb0b0"),
        *(block(sx + 30 + i * 11, deck, 7, 3, c) + block(sx + 30 + i * 11, deck, 7, 1, "#ffffff", ' opacity=".6"') for i, c in enumerate(("#ffcf66", "#7ff0dc", "#ff8fb0"))),
        block(sx + sw - 40, deck + 10, 11, 8, "#140d2b"), block(sx + sw - 35, deck + 12, 1, 4, "#ffcf66"),
        text.draw(sx + sw - 24, deck + 8, "COIN", fill="#a08fe0"),
        block(0, h - SLAB, right, SLAB, "#1d2140"), block(0, h - SLAB, right, 1, "#3c4166"), block(0, h - 1, right, 1, "#0f1228"),
    ]

    # Sky inside the screen
    bands = ["#0c0f33", "#151542", "#231b56", "#3a2268", "#5a2a74", "#86356f", "#b84a68"]
    tall = (ground - sy) / len(bands)
    sky = [block(sx, sy + i * tall, sw, tall + 1, c) for i, c in enumerate(bands)]
    for i, c in enumerate(bands[1:], 1):  # dithered joins
        y = round(sy + i * tall)
        sky.append(cells([(x, y - 1, 1, 1) for x in range(sx, sx + sw, 2)] + [(x, y - 3, 1, 1) for x in range(sx + 1, sx + sw, 4)], c))
    sky.append(cells([(rng.randrange(sx + 2, sx + sw - 2), rng.randrange(sy + 14, sy + 70), 1, 1) for _ in range(sw // 5)], "#c9d2ff"))
    for color, low, high, seed in (("#4a2768", 14, 46, 4), ("#2b1d52", 8, 30, 7)):
        r, x, houses, lamps = random.Random(seed), sx, [], []
        while x < sx + sw:
            a, b = min(r.randint(7, 15), sx + sw - x), r.randint(low, high)
            houses.append((x, ground - b, a, b))
            lamps += [(x + i, ground - b + j, 1, 1) for j in range(3, b - 2, 4) for i in range(2, a - 2, 3) if r.random() > .72]
            x += a
        sky += [cells(houses, color), cells(lamps, "#c9708a" if low == 14 else "#7a5aa0")]
    land = [block(sx, ground, sw, 13, "#1b1638"), block(sx, ground, sw, 1, "#8f8cff"), cells([(x, ground + 7, 6, 1) for x in range(sx + 3, sx + sw - 6, 13)], "#ffcf66")]

    # Buildings
    def middle(col: float) -> float:
        return left + col * pitch + 2

    def passing(col: float) -> float:
        return STRIKE_FROM + (STRIKE_TO - STRIKE_FROM) * (middle(col) - sx) / sw

    towers, bombs, blasts, bits = [], [], [], []
    back = LOOP / 2
    for col, week in sorted(weeks.items()):
        x, y = left + col * pitch, ground
        shape, windows = "", []
        ordered = sorted(week, key=lambda d: d.date)
        for day, size in zip(ordered, raw[col]):
            size = max(3, round(size * fit))
            y -= size
            wall, lit, dim, glass = FLOORS[day.level]
            shape += block(x, y, 4, size, wall) + block(x, y, 1, size, lit) + block(x + 3, y, 1, size, dim) + block(x, y, 4, 1, lit)
            windows += [(x + 1, j, 2, 1) for j in range(y + 2, y + size - 1, 3)]
        shape += cells(windows, "#fff3c0")
        height = ground - y
        if height > 40:
            shape += block(x + 1, y - 5, 1, 5, "#e4e9fb") + block(x + 1, y - 6, 1, 1, "#ff5a6a", ' class="blink"')
        special = col == boss
        hit = FINALE if special else passing(col) + FALL
        start = BUILD_FROM + (BUILD_TO - BUILD_FROM) * col / max(1, box.weeks - 1)
        if special:  # reset it after it has sunk and before it rises again
            back = start + (DOWN + LOOP) / 2 - hit
        towers.append(f'<g class="fall{" last" if special else ""}" style="{after(hit)}"><g class="rise" style="--h:{height + 8}px;{after(start)}">{shape}</g></g>')
        cx = middle(col)
        spots = [(cx, ground - 6)] if height < 16 else [(cx, y + 4), (cx + rng.choice((-3, 3)), ground - 7)]
        if special:
            spots = [(cx + rng.randint(-14, 14), ground - 6 - i * height / 9) for i in range(9)]
        else:
            bombs.append(f'<g transform="translate({n(cx - 1)} {sy + 34})"><g class="bomb" style="--d:{n(y - sy - 34)}px;{after(hit - FALL)}">{block(0, 0, 3, 4, "#fff3c0")}{block(0, -4, 3, 4, "#ff8a3c")}{block(1, -8, 1, 4, "#e0435c")}</g></g>')
        for i, (bx, by) in enumerate(spots):
            when = hit + i * (.09 if special else .12)
            frames = "".join(f'<use href="#b{k}" class="pop" style="{after(when + k * .09)}"/>' for k in range(4))
            blasts.append(f'<g transform="translate({n(bx)} {n(by)}){" scale(2)" if special else ""}">{frames}</g>')
        colors = [FLOORS[d.level] for d in ordered]
        for _ in range(64 if special else min(11, 3 + height // 6)):
            tone = rng.choice(colors)
            up = rng.uniform(3, max(4, height))
            reach = rng.uniform(-1, 1) * (74 if special else 9 + height * .35)
            land_x = cx + reach
            if not sx + 3 < land_x < sx + sw - 6:
                land_x = cx - reach * .6
            land_x = min(sx + sw - 6, max(sx + 3, land_x))
            size = rng.choice((2, 2, 3) if height > 16 else (1, 2, 2))
            bits.append(
                f'<g transform="translate({n(cx)} {n(ground - up)})"><g class="bit{" far" if special else ""}" style="--x:{n(land_x - cx)}px;--y:{n(up - size + rng.randint(0, 4))}px;--u:{n(-rng.uniform(10, 52 if special else 14 + height * .4))}px;{after(hit + rng.uniform(0, .5 if special else .1))}">'
                f'{block(0, 0, size, size, tone[0])}{block(0, 0, size, 1, tone[1])}</g></g>'
            )

    # The saucer flies the length of the year, then comes back for the biggest day.
    goal = middle(boss) if boss is not None else sx + sw / 2
    beam = (
        f'<g class="beam">{block(goal - 5, sy + 30, 11, ground - sy - 30, "#7ff0dc", " opacity=\".45\"")}{block(goal - 2, sy + 30, 5, ground - sy - 30, "#eafffa")}</g>'
        if boss is not None else ""
    )
    hover = sy + 15
    place = lambda x, y=hover: f"transform:translate({n(x)}px,{n(y)}px)"
    saucer = f'<g class="saucer"><g transform="translate(-21 0)">{sprite("ufo")}{cells([(9, 15, 2, 2), (17, 15, 2, 2), (25, 15, 2, 2)], "#ffcf66", " class=\"blink\"")}{cells([(13, 15, 2, 2), (21, 15, 2, 2), (29, 15, 2, 2)], "#7ff0dc", " class=\"blink late\"")}</g></g>'

    streak = f"{stats['longest_streak']} DAY" + ("" if stats["longest_streak"] == 1 else "S")
    hud = [("SCORE", str(stats["total"])), ("BEST DAY", str(stats["max_day"])), ("BEST STREAK", streak)]
    if box is NARROW:
        hud = hud[:2]
    panel, slot = "", sw / len(hud)
    for i, (name, value) in enumerate(hud):
        total = text.width(name + " " + value, "text")
        x = sx + 5 if i == 0 else sx + sw - 5 - total if i == len(hud) - 1 else sx + (sw - total) / 2
        panel += text.draw(x, sy + 1, name, fill="#ff8fb0") + text.draw(x + text.width(name + " ", "text"), sy + 1, value, fill="#ffffff")

    lines = ["Ship. Break. Rebuild."] if box is WIDE else ["Ship. Break.", "Rebuild."]
    font = "big" if box is WIDE else "title"
    motto, step = "", 17
    for i, words in enumerate(lines):
        x, y = sx + (sw - text.width(words, font)) / 2, sy + 40 + i * step
        motto += "".join(text.draw(x + a, y + b, words, font, c) for a, b, c in ((2, 2, "#5a1440"), (0, 0, "#ffcf66")))

    flight = "".join(
        f"{s * seconds / LOOP * 100:.2f}%{{opacity:1;transform:translate(calc(var(--x)*{s}),calc(var(--y)*{s * s:.2f} + var(--u)*{4 * s * (1 - s):.2f}))}}"
        for seconds in (0.9,) for s in (.01, .15, .3, .45, .6, .75, .9, 1)
    )
    end = "transform:translate(var(--x),var(--y))"
    lift_from, lift_to = -34, h + 4
    style = f"""
.pop,.bomb,.bit,.beam,.motto,.saucer{{opacity:0}}.lift{{transform:translateY({h - 40}px)}}
@media (prefers-reduced-motion:no-preference){{
.rise,.fall,.pop,.bomb,.bit,.beam,.motto,.saucer,.rubble,.shake{{animation:{LOOP:g}s linear infinite both}}
.rise{{animation-name:rise}}.fall{{animation-name:fall;animation-timing-function:step-end}}.last{{animation-name:last}}.pop{{animation-name:pop;animation-timing-function:step-end}}.bomb{{animation-name:bomb}}.bit{{animation-name:bit}}
.beam{{animation-name:beam;animation-timing-function:step-end}}.motto{{animation-name:motto;animation-timing-function:step-end}}.saucer{{animation-name:saucer}}.rubble{{animation-name:rubble;animation-timing-function:step-end}}.shake{{animation-name:shake;animation-timing-function:step-end}}
.blink{{animation:blink .8s step-end infinite}}.late{{animation-delay:.4s}}.lift{{animation:lift 8s linear infinite}}
}}
@keyframes blink{{0%{{opacity:1}}50%{{opacity:.25}}}}
@keyframes lift{{0%,34%{{transform:translateY({lift_from}px)}}44%,56%{{transform:translateY({lift_to}px)}}66%,100%{{transform:translateY({lift_from}px)}}}}
@keyframes rise{{0%{{transform:translateY(var(--h));animation-timing-function:steps(9)}}3.4%,{share(DOWN)}{{transform:none}}{share(DOWN + .02)},100%{{transform:translateY(var(--h))}}}}
@keyframes fall{{0%{{opacity:1}}.6%{{opacity:0}}50%,100%{{opacity:1}}}}
@keyframes last{{0%{{opacity:1}}.6%{{opacity:0}}{share(back)},100%{{opacity:1}}}}
@keyframes pop{{0%{{opacity:0}}.01%{{opacity:1}}.62%,100%{{opacity:0}}}}
@keyframes bomb{{0%{{opacity:0;transform:none}}.01%{{opacity:1;transform:none;animation-timing-function:ease-in}}{share(FALL)}{{opacity:1;transform:translateY(var(--d))}}{share(FALL + .01)},100%{{opacity:0;transform:translateY(var(--d))}}}}
@keyframes bit{{0%{{opacity:0}}{flight}55%{{opacity:1;{end}}}55.1%,100%{{opacity:0;{end}}}}}
@keyframes beam{{0%{{opacity:0}}{share(BEAM)}{{opacity:1}}{share(BEAM + .1)}{{opacity:.4}}{share(BEAM + .2)}{{opacity:1}}{share(BEAM + .3)}{{opacity:.4}}{share(BEAM + .4)}{{opacity:1}}{share(FINALE + .25)},100%{{opacity:0}}}}
@keyframes motto{{0%{{opacity:0}}{share(MOTTO)}{{opacity:1}}{share(MOTTO + .15)}{{opacity:0}}{share(MOTTO + .3)}{{opacity:1}}{share(SWEEP)},100%{{opacity:0}}}}
@keyframes saucer{{0%,{share(SAUCER_IN)}{{opacity:1;{place(sx - 30)}}}{share(STRIKE_FROM)}{{{place(sx)}}}{share(STRIKE_TO)}{{{place(sx + sw)};animation-timing-function:ease-in-out}}{share(BEAM - .1)},{share(FINALE + .4)}{{{place(goal)};animation-timing-function:ease-in}}{share(FINALE + 1.1)},100%{{opacity:1;{place(goal - 30, sy - 40)}}}}}
@keyframes rubble{{0%{{opacity:0}}{share(STRIKE_FROM - .1)}{{opacity:1}}{share(SWEEP)}{{opacity:0}}{share(SWEEP + .12)}{{opacity:1}}{share(SWEEP + .24)}{{opacity:0}}{share(SWEEP + .36)}{{opacity:1}}{share(SWEEP + .5)},100%{{opacity:0}}}}
@keyframes shake{{0%{{transform:none}}{"".join(f"{share(STRIKE_FROM + FALL + i * .2)}{{transform:translate({(0, 1, 0, -1)[i % 4]}px,{i % 2}px)}}" for i in range(20))}{share(STRIKE_TO + FALL + .1)}{{transform:none}}{"".join(f"{share(FINALE + i * .08)}{{transform:translate({(3, -3, 2, -2, 1, -1, 1, 0)[i]}px,{(-2, 2, -1, 2, -1, 1, 0, 0)[i]}px)}}" for i in range(8))}}}
"""
    style = "".join(line.strip() for line in style.splitlines())
    booms = "".join(f'<g id="b{i}"><g transform="translate(-20 -20)">{sprite(f"boom{i}")}</g></g>' for i in range(4))
    body = (
        "".join(room)
        + f'<g clip-path="url(#screen)">{"".join(sky)}<g class="shake">{"".join(land)}'
        + f'<g clip-path="url(#above)">{"".join(towers)}</g><g class="rubble">{"".join(bits)}</g>{beam}{"".join(bombs)}{"".join(blasts)}</g>{saucer}'
        + f'<g class="motto">{motto}</g>{block(sx, sy, sw, 11, "#0a0717", " opacity=\".72\"")}{panel}'
        + cells([(sx, y, sw, 1) for y in range(sy, sy + sh, 3)], "#000", ' opacity=".1"')
        + f'</g>{block(sx, sy, 1, 1, "#0a0717")}{block(sx + sw - 1, sy, 1, 1, "#0a0717")}{block(sx, sy + sh - 1, 1, 1, "#0a0717")}{block(sx + sw - 1, sy + sh - 1, 1, 1, "#0a0717")}'
    )
    letters = "".join(f'<path id="{key}" d="{shape}"/>' for key, shape in text.used.items())
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w * 5}" height="{h * 5}" shape-rendering="crispEdges" role="img" aria-labelledby="t">'
        f'<title id="t">{stats["total"]:,} GitHub contributions in the last year, drawn as an arcade city</title>'
        f'<defs><clipPath id="screen"><rect x="{sx}" y="{sy}" width="{sw}" height="{sh}"/></clipPath><clipPath id="above"><rect x="{sx - 9}" y="{sy - 20}" width="{sw + 18}" height="{ground - sy + 20}"/></clipPath>{booms}{letters}</defs>'
        f"<style>{style}</style>{body}</svg>\n"
    )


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
