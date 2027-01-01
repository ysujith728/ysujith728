#!/usr/bin/env python3
"""Commit City: a year of GitHub contributions, built, blown apart and rebuilt.

Writes two animated SVGs, one for wide screens and one for phones. The drawing
uses CSS animation only, so it runs inside a GitHub README, and it stands still
as a finished city when the visitor's system asks for reduced motion.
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

# Letter outlines (Archivo) and the robot, so the picture needs no fonts or images.
ART = json.loads((Path(__file__).parent / "city_art.json").read_text(encoding="utf-8"))

# Top, left and right face of a tower for each contribution level.
FACES = {
    1: ("#b9c4ff", "#6d72f6", "#4238b8"),
    2: ("#9be2ff", "#22a9ef", "#0c6cb4"),
    3: ("#a5fbff", "#0fc6dc", "#0a7f9c"),
    4: ("#a4ffd6", "#19d493", "#07875f"),
}
NIGHT, LINE, WHITE = "#17143d", "#ffc629", "#ffffff"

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


def fmt(value: float) -> str:
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


# One loop, in seconds.
LOOP = 18.0
BUILD_FROM, BUILD_TO = 0.4, 5.9
STRIKE_FROM, STRIKE_TO = 8.6, 12.6
FINALE = 13.5
SWEEP = 17.0


@dataclass
class Layout:
    width: int
    height: int
    weeks: int
    unit: float          # length of one day on the ground, in pixels
    left: float          # where the first week starts
    edge: int            # distance of the line from the side of the picture
    run: int             # height of the line's horizontal stretch above the bottom
    corner: int
    tape: int
    tallest: float
    robot: float
    title: Tuple[float, float, float]
    note: Tuple[float, float, float]
    motto: float         # height of the closing words
    month: float


WIDE = Layout(1000, 680, 53, 15.0, 128, 70, 62, 80, 17, 262, 1.12, (130, 88, 50), (130, 128, 23), 330, 15)
NARROW = Layout(640, 700, 26, 18.4, 104, 50, 60, 52, 12, 215, 1.0, (92, 80, 38), (92, 116, 25), 352, 20)
TILT = math.radians(12)
FLATTEN = math.sin(0.8)


class Lettering:
    """Draws words from outlines and remembers which letters were used."""

    def __init__(self) -> None:
        self.used = {}

    def width(self, text: str, size: float, face: str, tight: float) -> float:
        return sum(ART[face][c][0] / 1000 * size + tight * size for c in text)

    def draw(self, text: str, x: float, y: float, size: float, face: str = "text", fill: str = WHITE, anchor: str = "start", extra: str = "") -> str:
        tight = -0.035 if face == "bold" else 0.0
        if anchor == "middle":
            x -= self.width(text, size, face, tight) / 2
        parts, pen = [], 0.0
        for c in text:
            advance, outline = ART[face][c]
            if outline:
                key = f"{face[0]}{ord(c)}"
                self.used[key] = outline
                parts.append(f'<use href="#{key}" x="{round(pen)}"/>')
            pen += advance + tight * 1000
        return f'<g transform="translate({fmt(x)} {fmt(y)}) scale({size / 1000:.4f})" fill="{fill}"{extra}>{"".join(parts)}</g>'

    def defs(self) -> str:
        return "".join(f'<path id="{key}" d="{outline}"/>' for key, outline in self.used.items())


def tower_height(day: ContributionDay, peak: int, tallest: float) -> float:
    return 13 + (tallest - 13) * (day.count / peak) ** 0.55


def wrap(letters: Lettering, text: str, size: float, room: float) -> List[str]:
    rows = [""]
    for word in text.split():
        longer = f"{rows[-1]} {word}".strip()
        if rows[-1] and letters.width(longer, size, "text", 0) > room:
            rows.append(word)
        else:
            rows[-1] = longer
    return rows


def build_svg(days: List[ContributionDay], stats: dict, box: Layout) -> str:
    rng = random.Random(728)
    letters = Lettering()
    last_col = max(d.col for d in days)
    first_col = max(0, last_col - box.weeks + 1)
    shown = [d for d in days if d.col >= first_col]
    cols = last_col - first_col + 1
    active = [d for d in shown if d.count > 0]
    peak_day = max(active, key=lambda d: d.count, default=None)
    peak = peak_day.count if peak_day else 1

    u = box.unit
    week = (u * math.cos(TILT), u * math.sin(TILT) * FLATTEN)
    row = (-u * math.sin(TILT), u * math.cos(TILT) * FLATTEN)
    floor_y = box.height - box.run
    # Leave room for the robot between the front corner and the line.
    top = floor_y - 52 - (box.weeks * week[1] + 7 * row[1]) - 12

    def at(col: float, line: float) -> Tuple[float, float]:
        return box.left + col * week[0] + line * row[0], top + col * week[1] + line * row[1]

    def poly(points, fill: str, extra: str = "") -> str:
        return f'<path fill="{fill}"{extra} d="M{"L".join(f"{fmt(x)} {fmt(y)}" for x, y in points)}Z"/>'

    def delay(seconds: float) -> str:
        return f"animation-delay:{seconds:.2f}s"

    # Deck
    pad, depth = 0.55, 13
    a, b, c, d = at(-pad, -pad), at(cols + pad, -pad), at(cols + pad, 7 + pad), at(-pad, 7 + pad)
    down = lambda p: (p[0], p[1] + depth)
    deck = [
        poly([down(d), down(c), down(b), b, c, d], "#000", ' opacity=".34" transform="translate(16 12)" filter="url(#soft)"'),
        poly([d, c, down(c), down(d)], "#3c33a0"),
        poly([c, b, down(b), down(c)], "#251f6b"),
        poly([a, b, c, d], "#2a2470"),
    ]
    lots = []
    for day in shown:
        x, y = day.col - first_col, day.row
        corners = [at(x + .1, y + .1), at(x + .9, y + .1), at(x + .9, y + .9), at(x + .1, y + .9)]
        lots.append("M" + "L".join(f"{fmt(p)} {fmt(q)}" for p, q in corners) + "Z")
    deck.append(f'<path fill="#393191" d="{"".join(lots)}"/>')

    # Plan the strikes: neighbouring weeks fall together, and the biggest day falls last.
    groups: List[List[ContributionDay]] = []
    others = sorted((x for x in active if x is not peak_day), key=lambda x: (x.col, x.row))
    n = min(9 if box is WIDE else 7, len(others))
    for i in range(n):
        groups.append(others[len(others) * i // n:len(others) * (i + 1) // n])
    strikes = []
    fall = {}
    for i, members in enumerate(groups):
        when = STRIKE_FROM + (STRIKE_TO - STRIKE_FROM) * i / max(1, n - 1)
        target = max(members, key=lambda x: x.count)
        strikes.append((when, target, False))
        for x in members:
            fall[x.date] = when + 0.03 * min(8, abs(x.col - target.col) + abs(x.row - target.row))
    if peak_day:
        strikes.append((FINALE, peak_day, True))
        fall[peak_day.date] = FINALE

    towers, shards = [], []
    label = ""
    for day in sorted(active, key=lambda x: at(x.col, x.row)[1]):
        x, y = day.col - first_col, day.row
        tall = tower_height(day, peak, box.tallest)
        p1, p2, p3, p4 = at(x + .08, y + .08), at(x + .92, y + .08), at(x + .92, y + .92), at(x + .08, y + .92)
        up = lambda p, h=tall: (p[0], p[1] - h)
        roof, near, far = FACES[day.level]
        shape = poly([p4, p3, up(p3), up(p4)], near) + poly([p3, p2, up(p2), up(p3)], far) + poly([up(p1), up(p2), up(p3), up(p4)], roof)
        if tall > 34:
            rows = int((tall - 10) // 9)
            marks = "".join(f"M{fmt(p4[0] + 2.4)} {fmt(p4[1] - 7 - i * 9)}L{fmt(p3[0] - 2)} {fmt(p3[1] - 7 - i * 9)}" for i in range(rows))
            shape += f'<path d="{marks}" stroke="#fff6cf" stroke-width="3" stroke-dasharray="2.6 2.4" opacity=".82"/>'
        built = BUILD_FROM + (BUILD_TO - BUILD_FROM) * (x + .5) / cols
        base = (p1[0] + p3[0]) / 2, p3[1]
        towers.append(
            f'<g class="up" style="transform-origin:{fmt(base[0])}px {fmt(base[1])}px;{delay(built)}">'
            f'<g class="hit" style="transform-origin:{fmt(base[0])}px {fmt(base[1])}px;{delay(fall[day.date])}">{shape}</g></g>'
        )
        # Pieces that fly out when it is hit.
        big = day is peak_day
        for _ in range(46 if big else 1 + day.level):
            lift = rng.uniform(.15, .95) * tall
            angle = rng.uniform(0, math.tau)
            reach = rng.uniform(.25, 1) * (230 if big else 44 + tall * .55)
            dx = math.cos(angle) * reach - (reach * .55 if big else 0)
            # Land on the deck, wherever the piece started.
            first, last = box.left + 4, box.left + cols * week[0] - 8
            land_x = base[0] + dx
            if not first < land_x < last:
                land_x = (first if land_x <= first else last) + rng.uniform(0, reach * .6) * (1 if land_x <= first else -1)
            slope = top + 3.5 * row[1] + (land_x - box.left) * week[1] / week[0]
            land_y = slope + rng.uniform(-.45, .5) * 7 * row[1]
            start_x, start_y = base[0], base[1] - lift
            rise = rng.uniform(.5, 1.1) * (150 if big else 34 + tall * .5)
            size = rng.choice("sml" if day.level > 2 else "ssm")
            shards.append(
                f'<g transform="translate({fmt(start_x)} {fmt(start_y)})"><use href="#{size}{day.level}" class="fly{" far" if big else ""}" '
                f'style="--x:{fmt(land_x - start_x)}px;--y:{fmt(land_y - start_y)}px;--h:{fmt(-rise)}px;--r:{rng.choice((-1, 1)) * rng.randint(200, 620)}deg;{delay(fall[day.date])}"/></g>'
            )
        if big:
            words = f"{day.count} on {day.date.day} {day.date.strftime('%b')}"
            size = 17 if box is WIDE else 23
            wide = letters.width(words, size, "text", 0) + size * 1.5
            cx = min(box.width - 18 - wide / 2, base[0])
            cy = base[1] - tall - size * 2.1
            label = (
                f'<g class="tag" style="{delay(built)}"><rect x="{fmt(cx - wide / 2)}" y="{fmt(cy - size * 1.15)}" width="{fmt(wide)}" height="{fmt(size * 1.8)}" rx="{fmt(size * .9)}" fill="{WHITE}"/>'
                f'{letters.draw(words, cx, cy + size * .12, size, fill=NIGHT, anchor="middle")}</g>'
            )

    # Meteors, flashes, shockwaves and the glow they leave.
    meteors, blasts, scorch = [], [], []
    jolts = [(0.0, 0.0, 0.0)]
    for when, day, big in strikes:
        x, y = at(day.col - first_col + .5, day.row + .5)
        hit_y = y - tower_height(day, peak, box.tallest) * (.8 if big else .5)
        grow = 2.7 if big else 1.0
        meteors.append(
            f'<g transform="translate({fmt(x)} {fmt(hit_y)}) scale({1.9 if big else 1})"><g class="drop" style="{delay(when - .55)}">'
            f'<path d="M0 0L64 -150L-5 -9Z" fill="url(#tail)"/><circle r="7" fill="#fff4c4"/><circle r="13" fill="{LINE}" opacity=".45"/></g></g>'
        )
        scorch.append(f'<g transform="translate({fmt(x)} {fmt(y)}) scale({grow})"><ellipse class="burn" style="{delay(when)}" rx="46" ry="25" fill="url(#ember)"/></g>')
        blasts.append(
            f'<g transform="translate({fmt(x)} {fmt(y)}) scale({grow})">'
            f'<ellipse class="ring" style="{delay(when)}" rx="92" ry="52" fill="none" stroke="#ffe9a8" stroke-width="4"/>'
            f'<ellipse class="ring" style="{delay(when + .12)}" rx="66" ry="37" fill="none" stroke="#ff8a4c" stroke-width="6"/>'
            f'<g transform="translate(0 {fmt((hit_y - y) / grow * .6)})"><circle class="boom" style="{delay(when)}" r="58" fill="url(#blast)"/>'
            f'<path class="star" style="{delay(when)}" fill="#fffbe6" d="{burst(rng)}"/></g></g>'
        )
        push = 9 if big else 3
        jolts += [(when, 0, 0), (when + .05, -push, push * .8), (when + .12, push * .8, -push * .6), (when + .2, -push * .4, push * .3), (when + .3, 0, 0)]
    jolts.append((LOOP, 0, 0))
    shake = "".join(f"{t / LOOP * 100:.2f}%{{transform:translate({fmt(x)}px,{fmt(y)}px)}}" for t, x, y in jolts)

    # Months along the front of the deck
    months, previous = [], -99.0
    for day in shown:
        if day.date.day <= 7 and day.row == 0:
            x, y = at(day.col - first_col + .5, 7 + pad)
            if x - previous > box.month * 2.6:
                months.append(letters.draw(day.date.strftime("%b"), x, y + depth + box.month * 1.2, box.month, fill="#b9b2ff", anchor="middle"))
                previous = x

    title = f"{stats['total']:,} contributions in a year"
    streak = f"{stats['longest_streak']} day" + ("" if stats["longest_streak"] == 1 else "s")
    note = f"Built week by week, blown apart, rebuilt. Longest streak: {streak}."
    if box is NARROW:
        note += " This shows the last six months."
    copy = letters.draw(title, *box.title[:2], box.title[2], "bold")
    for i, words in enumerate(wrap(letters, note, box.note[2], box.width - box.note[0] - box.edge - 24)):
        copy += letters.draw(words, box.note[0], box.note[1] + i * box.note[2] * 1.34, box.note[2], fill="#d3ceff")

    motto_y, words = box.motto, "Ship. Break. Rebuild."
    motto = (box.width - 2 * box.edge - 70) / letters.width(words, 1, "bold", -0.035)
    slogan = letters.draw(words, box.width / 2, motto_y, motto, "bold", LINE, "middle")

    embers = "".join(
        f'<circle class="ember" cx="{fmt(px)}" cy="{fmt(top + 3.5 * row[1] + (px - box.left) * week[1] / week[0] + rng.uniform(-24, 24))}" r="{fmt(rng.uniform(1.4, 3.2))}" '
        f'fill="{rng.choice(["#ffc629", "#ff9d5c", "#ffe9a8"])}" style="{delay(STRIKE_FROM + .6 + i * .16)}"/>'
        for i, px in enumerate(sorted(rng.uniform(box.left, box.left + cols * week[0]) for _ in range(30)))
    )

    w, h, e, r = box.width, box.height, box.edge, box.corner
    route = f"M{e} -20V{floor_y - r}Q{e} {floor_y} {e + r} {floor_y}H{w - e - r}Q{w - e} {floor_y} {w - e} {floor_y + r * .9:.0f}V{h + 20}"
    start, stop = box.left - 6, box.left + cols * week[0] - 12
    p = lambda seconds: f"{seconds / LOOP * 100:.2f}%"

    cubes = ""
    for level, (roof, near, far) in FACES.items():
        for name, k in (("s", 2.6), ("m", 4), ("l", 5.8)):
            cubes += (
                f'<g id="{name}{level}"><path fill="{roof}" d="M0 {fmt(-k)}L{fmt(k)} {fmt(-k * .4)}L0 {fmt(k * .2)}L{fmt(-k)} {fmt(-k * .4)}Z"/>'
                f'<path fill="{near}" d="M{fmt(-k)} {fmt(-k * .4)}L0 {fmt(k * .2)}V{fmt(k * 1.3)}L{fmt(-k)} {fmt(k * .7)}Z"/>'
                f'<path fill="{far}" d="M{fmt(k)} {fmt(-k * .4)}L0 {fmt(k * .2)}V{fmt(k * 1.3)}L{fmt(k)} {fmt(k * .7)}Z"/></g>'
            )

    # Flight path of a piece: out and up, then down onto the deck. Times are shares of the loop.
    def flight(name: str, seconds: float) -> str:
        steps = "".join(
            f"{seconds * s / LOOP * 100:.2f}%{{opacity:1;transform:translate(calc(var(--x)*{s:.2f}),calc(var(--y)*{s:.2f} + var(--h)*{4 * s * (1 - s):.2f})) rotate(calc(var(--r)*{s:.2f}))}}"
            for s in (.001, .12, .25, .38, .5, .62, .75, .88, 1)
        )
        end = "transform:translate(var(--x),var(--y)) rotate(var(--r))"
        return f"@keyframes {name}{{0%{{opacity:0}}{steps}50%{{opacity:1;{end}}}50.1%,100%{{opacity:0;{end}}}}}"

    style = f"""
.fly,.drop,.ring,.boom,.star,.burn,.ember,.motto,.flash{{opacity:0}}
.robot{{transform:translate({fmt(stop)}px,{floor_y}px)}}
@media (prefers-reduced-motion:no-preference){{
.up,.hit,.fly,.drop,.ring,.boom,.star,.burn,.ember,.tag,.motto,.flash,.robot,.city,.rubble{{animation:{LOOP:g}s linear infinite both}}
.up{{animation-name:up}}.hit{{animation-name:hit}}.fly{{animation-name:fly}}.far{{animation-name:far}}
.drop{{animation-name:drop}}.ring{{animation-name:ring}}.boom{{animation-name:boom}}.star{{animation-name:star}}.burn{{animation-name:burn}}
.ember{{animation-name:ember}}.tag{{animation-name:tag}}.motto{{animation-name:motto;transform-origin:{w / 2:g}px {motto_y}px}}.flash{{animation-name:flash}}
.robot{{animation-name:drive}}.city{{animation-name:shake}}.rubble{{animation-name:rubble}}
}}
@keyframes up{{0%{{transform:scaleY(0);animation-timing-function:ease-out}}1.6%{{transform:scaleY(1.16)}}2.5%{{transform:scaleY(.95)}}3.3%,55%{{transform:none}}55.1%,100%{{transform:scaleY(0)}}}}
@keyframes hit{{0%{{transform:none;filter:none}}.05%{{filter:brightness(2.2)}}.6%{{transform:scale(1.25,.8);opacity:1}}1.6%{{transform:scale(1.5,0);opacity:0;filter:none}}27.7%{{transform:none;opacity:0}}27.8%,100%{{transform:none;opacity:1}}}}
{flight("fly", 1.05)}{flight("far", 1.7)}
@keyframes drop{{0%{{opacity:0;transform:translate(220px,-516px)}}.1%{{opacity:1;transform:translate(220px,-516px);animation-timing-function:ease-in}}3.05%{{opacity:1;transform:none}}3.1%,100%{{opacity:0;transform:none}}}}
@keyframes ring{{0%{{opacity:0;transform:scale(.08)}}.02%{{opacity:1;transform:scale(.08);animation-timing-function:ease-out}}4.4%,100%{{opacity:0;transform:none}}}}
@keyframes boom{{0%{{opacity:0;transform:scale(.2)}}.02%{{opacity:1;transform:scale(.2);animation-timing-function:ease-out}}.9%{{opacity:1;transform:scale(1.15)}}4%,100%{{opacity:0;transform:scale(.8)}}}}
@keyframes star{{0%{{opacity:0;transform:scale(.2)}}.02%{{opacity:1;transform:scale(.2);animation-timing-function:ease-out}}.8%{{opacity:1;transform:none}}1.7%,100%{{opacity:0;transform:scale(1.3)}}}}
@keyframes burn{{0%,.3%{{opacity:0}}1%{{opacity:1}}12%{{opacity:.6}}18%,100%{{opacity:0}}}}
@keyframes ember{{0%{{opacity:0;transform:none}}2%{{opacity:.95}}12%,100%{{opacity:0;transform:translate(22px,-190px)}}}}
@keyframes tag{{0%,2.5%{{opacity:0}}4%{{opacity:1}}{p(FINALE - .15 - BUILD_TO)}{{opacity:1}}{p(FINALE - BUILD_TO + .02)},100%{{opacity:0}}}}
@keyframes motto{{0%,{p(FINALE + .55)}{{opacity:0;transform:scale(1.5);animation-timing-function:cubic-bezier(.2,.9,.3,1)}}{p(FINALE + .95)},{p(SWEEP - .25)}{{opacity:1;transform:none}}{p(SWEEP + .1)},100%{{opacity:0;transform:none}}}}
@keyframes flash{{0%,{p(FINALE - .01)}{{opacity:0}}{p(FINALE + .04)}{{opacity:.3}}{p(FINALE + .7)},100%{{opacity:0}}}}
@keyframes drive{{0%{{transform:translate({fmt(-80)}px,{floor_y}px)}}{p(BUILD_FROM)}{{transform:translate({fmt(start)}px,{floor_y}px)}}{p(BUILD_TO)}{{transform:translate({fmt(stop)}px,{floor_y}px);animation-timing-function:ease-in}}{p(BUILD_TO + .9)},100%{{transform:translate({w + 90}px,{floor_y}px)}}}}
@keyframes rubble{{0%,{p(STRIKE_FROM - .3)}{{opacity:0}}{p(STRIKE_FROM - .2)},{p(SWEEP - .1)}{{opacity:1}}{p(SWEEP + .5)},100%{{opacity:0}}}}
@keyframes shake{{{shake}}}
"""
    style = "".join(line.strip() for line in style.splitlines())
    glow_x, glow_y = at(cols / 2, 3.5)
    body = f"""<rect width="{w}" height="{h}" fill="{NIGHT}"/>
<ellipse cx="{fmt(glow_x)}" cy="{fmt(glow_y)}" rx="{w * .6:.0f}" ry="{h * .5:.0f}" fill="url(#pool)"/>
<path d="{route}" fill="none" stroke="{LINE}" stroke-width="{box.tape}"/>
<g>{copy}</g>
<g class="city"><g>{"".join(deck)}</g><g>{"".join(months)}</g><g>{"".join(scorch)}</g><g>{"".join(towers)}</g>{label}<g class="rubble">{"".join(shards)}</g></g>
<g>{"".join(blasts)}</g><g>{"".join(meteors)}</g><g>{embers}</g>
<g class="robot"><ellipse cx="4" cy="6" rx="46" ry="22" fill="#000" opacity=".3"/><g transform="scale({box.robot})">{ART["robot"]}</g></g>
<rect class="flash" width="{w}" height="{h}" fill="#ff7a3c"/>
<g class="motto">{slogan}</g>"""
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">
<title id="t">{stats['total']:,} GitHub contributions in the last year, drawn as a city</title>
<defs>
<radialGradient id="pool"><stop stop-color="#4a3fc0" stop-opacity=".75"/><stop offset="1" stop-color="#4a3fc0" stop-opacity="0"/></radialGradient>
<radialGradient id="blast"><stop stop-color="#fff"/><stop offset=".3" stop-color="#ffe27a"/><stop offset=".62" stop-color="#ff7a3c" stop-opacity=".8"/><stop offset="1" stop-color="#f0402f" stop-opacity="0"/></radialGradient>
<radialGradient id="ember"><stop stop-color="#ffb04a"/><stop offset=".45" stop-color="#f0402f" stop-opacity=".7"/><stop offset="1" stop-color="#f0402f" stop-opacity="0"/></radialGradient>
<linearGradient id="tail" x1="0" y1="1" x2=".9" y2="0"><stop stop-color="#fff4c4"/><stop offset=".35" stop-color="#ffb02e"/><stop offset="1" stop-color="#f0402f" stop-opacity="0"/></linearGradient>
<filter id="soft" x="-10%" y="-20%" width="120%" height="150%"><feGaussianBlur stdDeviation="9"/></filter>
{cubes}{letters.defs()}
</defs>
<style>{style}</style>
{body}
</svg>
"""


def burst(rng: random.Random) -> str:
    """A jagged star for the instant of impact."""
    points = []
    for i in range(18):
        angle, reach = i * math.tau / 18, rng.uniform(44, 74) if i % 2 else rng.uniform(15, 23)
        points.append(f"{fmt(math.cos(angle) * reach)} {fmt(math.sin(angle) * reach)}")
    return "M" + "L".join(points) + "Z"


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
