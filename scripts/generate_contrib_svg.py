#!/usr/bin/env python3
"""A year of GitHub contributions as a star that collapses, explodes and re-forms.

Each ray is a day, running clockwise from the top, and its length is that day's
contribution count. Writes two animated SVGs, one for wide screens and one for
phones. They use CSS animation only, so they run inside a GitHub README, and
they show the finished star standing still when the visitor's system asks for
reduced motion.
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

# Letter outlines (Jost), so the picture needs no fonts.
ART = json.loads((Path(__file__).parent / "lettering.json").read_text(encoding="utf-8"))

SKY = "#070a13"
HEAT = {1: "#ff7a3c", 2: "#ffab4f", 3: "#ffd98a", 4: "#fff6dd"}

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
GROW_FROM, GROW_TO = 0.5, 5.2
COLLAPSE, BURST = 7.9, 9.2
MOTTO, RETURN, CORE = 10.3, 13.2, 15.3


@dataclass
class Layout:
    width: int
    height: int
    center: Tuple[int, int]
    radius: int
    longest: int
    sun: Tuple[int, int]  # the sun at the top of the page, measured from this picture
    edge: int
    title: Tuple[int, int]
    small: int
    month: int


# The sun's position follows from the panel heights in scripts/scenes/plan.mjs.
WIDE = Layout(1000, 900, (500, 452), 150, 186, (500, 318 - 3850), 70, (94, 58), 22, 14)
NARROW = Layout(640, 860, (320, 452), 122, 146, (320, 300 - 6160), 56, (92, 60), 27, 15)


def n(value: float) -> str:
    text = f"{value:.1f}".rstrip("0").rstrip(".")
    return "0" if text in ("", "-0") else text


def share(seconds: float) -> str:
    return f"{seconds / LOOP * 100:.2f}%"


class Lettering:
    """Draws words from outlines and remembers which letters were used."""

    def __init__(self) -> None:
        self.used = {}

    def width(self, words: str, size: float, face: str) -> float:
        return sum(ART[face][c][0] for c in words) * size / 1000

    def draw(self, x: float, y: float, words: str, size: float, face: str = "regular", fill: str = "#fff", anchor: str = "start") -> str:
        x -= self.width(words, size, face) * {"start": 0, "middle": .5, "end": 1}[anchor]
        out, pen = [], 0
        for c in words:
            advance, shape = ART[face][c]
            if shape:
                key = f"{face[0]}{ord(c)}"
                self.used[key] = shape
                out.append(f'<use href="#{key}" x="{pen}"/>')
            pen += advance
        return f'<g transform="translate({n(x)} {n(y)}) scale({size / 1000:.4f})" fill="{fill}">{"".join(out)}</g>'


def after(seconds: float) -> str:
    return f"animation-delay:{seconds:.2f}s"


def build_svg(days: List[ContributionDay], stats: dict, box: Layout) -> str:
    rng = random.Random(728)
    text = Lettering()
    w, h = box.width, box.height
    cx, cy = box.center
    radius = box.radius
    wide = box is WIDE
    days = days[-371:]
    peak = max((d.count for d in days), default=1) or 1
    turn = 360 / max(1, len(days))

    rays, quiet, months, bits = [], [], [], []
    for i, day in enumerate(days):
        angle = (i + .5) * turn
        if day.date.day == 1 and i < len(days) - 12:
            a = math.radians(angle)
            r = radius - box.month * 1.75
            months.append(text.draw(cx + math.sin(a) * r, cy - math.cos(a) * r + box.month * .35, day.date.strftime("%b"), box.month, fill="#ffcf96", anchor="middle"))
        if day.count <= 0:
            a = math.radians(angle)
            quiet.append(f"M{n(cx + math.sin(a) * (radius + 13))} {n(cy - math.cos(a) * (radius + 13))}h.01")
            continue
        size = 9 + (box.longest - 9) * (day.count / peak) ** .5
        color = HEAT[day.level]
        thick = 2 + day.level * .35
        when = GROW_FROM + (GROW_TO - GROW_FROM) * i / len(days)
        glow = f'<path d="M0 {-radius - 9}v{n(-size)}" stroke="{color}" stroke-width="{n(thick * 3.6)}" opacity=".2"/>' if day.level > 1 else ""
        tip = f'<circle cy="{n(-radius - 9 - size)}" r="{n(thick * 1.1)}" fill="#fff"/>' if day.level > 2 else ""
        rays.append(
            f'<g transform="rotate({angle:.2f})"><g class="ray" style="{after(when)}">{glow}'
            f'<path d="M0 {-radius - 9}v{n(-size)}" stroke="{color}" stroke-width="{n(thick)}"/>{tip}</g></g>'
        )
        for _ in range(1 + day.level):  # the same days, as debris
            bits.append((angle + rng.uniform(-9, 9), color, rng.uniform(1.3, 1.6 + day.level * .5)))
    for _ in range(150 if wide else 110):
        bits.append((rng.uniform(0, 360), rng.choice(["#7fe6d3", "#8fc4ff", "#ffd98a", "#ff9a5c", "#ffffff"]), rng.uniform(.8, 2)))
    far = math.hypot(max(cx, w - cx), max(cy, h - cy)) * .94
    debris = []
    for angle, color, size in bits:
        reach = far * rng.uniform(.16, 1) ** .7
        debris.append(
            f'<g transform="rotate({angle:.1f})"><rect class="bit" x="{n(-size)}" y="{n(-size)}" width="{n(size * 2)}" height="{n(size * 2)}" rx="{n(size)}" fill="{color}" '
            f'style="--r:{n(-reach)}px;--s:{n(rng.uniform(4, 11))};{after(rng.uniform(-.1, .12))}"/></g>'
        )

    dust = "".join(f"M{rng.randrange(w)} {rng.randrange(h)}h.01" for _ in range(w * h // 5200))
    bright = "".join(f"M{rng.randrange(w)} {rng.randrange(h)}h.01" for _ in range(w * h // 26000))
    sx, sy = box.sun
    orbit = h - 24 - sy
    label, words = box.small, "#97a2b8"
    title = ["My year", "in code"] if wide else ["My year in code"]
    copy = "".join(text.draw(box.edge, box.title[0] + i * box.title[1] * 1.02, line, box.title[1], "medium") for i, line in enumerate(title))
    best = max(days, key=lambda d: d.count, default=None)
    low = h - (92 if wide else 84)
    if best and best.count:
        copy += text.draw(box.edge, low, str(best.count), label * 2, "medium", "#ffd98a")
        copy += text.draw(box.edge, low + label * 1.35, f"on my best day, {best.date.day} {best.date.strftime('%B')}" if wide else f"best day, {best.date.day} {best.date.strftime('%b')}", label * .92, fill=words)
    run = stats["longest_streak"]
    copy += text.draw(w - box.edge, low, f"{run} day" + ("" if run == 1 else "s"), label * 2, "medium", "#ffd98a", "end")
    copy += text.draw(w - box.edge, low + label * 1.35, "in my longest streak" if wide else "longest streak", label * .92, fill=words, anchor="end")
    total = f"{stats['total']:,}"
    size = min(radius * .58, radius * 1.12 / max(.1, text.width(total, 1, "medium")))
    unit = min(label, radius * .15)
    face = text.draw(cx, cy + size * .22, total, size, "medium", anchor="middle") + text.draw(cx, cy + size * .22 + unit * 1.45, "contributions", unit, fill="#c9d1e0", anchor="middle")
    motto = "Ship. Break. Rebuild."
    big = min(92.0, (w - box.edge * 2) / text.width(motto, 1, "medium"))
    slogan = text.draw(cx, cy + big * .3, motto, big, "medium", anchor="middle")

    origin = f"transform-origin:{cx}px {cy}px"
    style = f"""
.bit,.flash,.wave,.cloud,.motto,.spark,.head{{opacity:0}}.star,.flash,.wave,.cloud,.motto,.body,.swirl,.head{{{origin}}}
@media (prefers-reduced-motion:no-preference){{
.ray,.bit,.flash,.wave,.cloud,.motto,.star,.body,.swirl,.head,.face{{animation:{LOOP:g}s linear infinite both}}
.ray{{animation-name:ray}}.bit{{animation-name:bit}}.flash{{animation-name:flash}}.wave{{animation-name:wave}}.cloud{{animation-name:cloud}}.motto{{animation-name:motto}}
.star{{animation-name:star}}.body{{animation-name:body}}.swirl{{animation-name:swirl}}.head{{animation-name:head}}.face{{animation-name:face}}
}}
@keyframes ray{{0%{{transform:scaleY(.01);opacity:0;animation-timing-function:cubic-bezier(.2,1.5,.4,1)}}4%,60%{{transform:none;opacity:1}}60.1%,100%{{transform:scaleY(.01);opacity:0}}}}
@keyframes head{{0%,{share(GROW_FROM - .05)}{{opacity:0;transform:none}}{share(GROW_FROM)}{{opacity:1;transform:none}}{share(GROW_TO)}{{opacity:1;transform:rotate(360deg)}}{share(GROW_TO + .4)},100%{{opacity:0;transform:rotate(360deg)}}}}
@keyframes star{{0%,{share(COLLAPSE)}{{transform:none;opacity:1;animation-timing-function:ease-in-out}}{share(COLLAPSE + .45)}{{transform:scale(1.06);opacity:1;animation-timing-function:cubic-bezier(.7,0,1,.5)}}{share(BURST)}{{transform:scale(.05) rotate(50deg);opacity:1}}{share(BURST + .02)},99.9%{{transform:scale(.05);opacity:0}}100%{{transform:none;opacity:1}}}}
@keyframes body{{0%,{share(COLLAPSE + .4)}{{transform:none;opacity:1;animation-timing-function:cubic-bezier(.7,0,1,.5)}}{share(BURST)}{{transform:scale(.07);opacity:1}}{share(BURST + .02)},{share(CORE - .1)}{{transform:scale(.01);opacity:0}}{share(CORE)}{{transform:scale(.05);opacity:1;animation-timing-function:cubic-bezier(.2,1.4,.4,1)}}100%{{transform:none;opacity:1}}}}
@keyframes face{{0%{{opacity:0}}{share(.5)},{share(COLLAPSE)}{{opacity:1}}{share(COLLAPSE + .5)},100%{{opacity:0}}}}
@keyframes flash{{0%,{share(BURST - .5)}{{opacity:0;transform:scale(.05)}}{share(BURST - .05)}{{opacity:1;transform:scale(.16);animation-timing-function:ease-out}}{share(BURST + .3)}{{opacity:1;transform:scale(1)}}{share(BURST + 1.5)},{share(CORE - .9)}{{opacity:0;transform:scale(1.25)}}{share(CORE - .89)}{{opacity:0;transform:scale(.08)}}{share(CORE)}{{opacity:.95;transform:scale(.2)}}100%{{opacity:0;transform:scale(.5)}}}}
@keyframes wave{{0%{{opacity:0;transform:scale(.04)}}.02%{{opacity:1;transform:scale(.04);animation-timing-function:cubic-bezier(.1,.7,.4,1)}}17%,100%{{opacity:0;transform:none}}}}
@keyframes cloud{{0%,{share(BURST)}{{opacity:0;transform:scale(.1);animation-timing-function:cubic-bezier(.1,.7,.3,1)}}{share(BURST + 1.5)}{{opacity:1;transform:scale(.92) rotate(8deg)}}{share(RETURN)}{{opacity:.8;transform:scale(1.04) rotate(16deg);animation-timing-function:ease-in}}{share(CORE)},100%{{opacity:0;transform:scale(.1) rotate(80deg)}}}}
@keyframes bit{{0%,{share(BURST)}{{opacity:0;transform:none}}{share(BURST + .02)}{{opacity:1;transform:translateY(0) scaleY(var(--s));animation-timing-function:cubic-bezier(.08,.75,.3,1)}}{share(BURST + 2.6)}{{opacity:1;transform:translateY(calc(var(--r)*.95))}}{share(RETURN)}{{opacity:.9;transform:translateY(var(--r));animation-timing-function:cubic-bezier(.7,0,.9,.5)}}{share(CORE)}{{opacity:1;transform:translateY(0) scaleY(calc(var(--s)*.5))}}{share(CORE + .05)},100%{{opacity:0;transform:none}}}}
@keyframes swirl{{0%,{share(BURST)}{{transform:none}}{share(RETURN)}{{transform:rotate(7deg);animation-timing-function:cubic-bezier(.6,0,.9,.6)}}{share(CORE)},100%{{transform:rotate(150deg)}}}}
@keyframes motto{{0%,{share(MOTTO)}{{opacity:0;transform:scale(.94);animation-timing-function:ease-out}}{share(MOTTO + .7)},{share(RETURN - .1)}{{opacity:1;transform:none}}{share(RETURN + .5)},100%{{opacity:0;transform:scale(.9)}}}}
"""
    style = "".join(line.strip() for line in style.splitlines())
    clouds = "".join(
        f'<ellipse cx="{n(cx + dx * w)}" cy="{n(cy + dy * h)}" rx="{n(rx * w)}" ry="{n(ry * h)}" fill="url(#{g})" transform="rotate({a} {cx} {cy})"/>'
        for dx, dy, rx, ry, a, g in ((-.13, -.07, .36, .2, -24, "rust"), (.15, .06, .34, .21, 18, "teal"), (.05, -.13, .28, .15, 62, "gold"), (-.08, .14, .3, .15, 8, "blue"), (0, 0, .2, .17, 0, "rust"))
    )
    letters = "".join(f'<path id="{key}" d="{shape}"/>' for key, shape in text.used.items())
    fade = lambda name, color, top: f'<radialGradient id="{name}"><stop stop-color="{color}" stop-opacity="{top}"/><stop offset=".55" stop-color="{color}" stop-opacity="{top * .32:.2f}"/><stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">
<title id="t">{total} GitHub contributions in the last year, drawn as a star</title>
<defs>{letters}{fade("rust", "#e2562a", .5)}{fade("teal", "#1fa39a", .5)}{fade("gold", "#ffb44d", .42)}{fade("blue", "#3f7fe0", .42)}
<radialGradient id="corona"><stop offset=".3" stop-color="#ffd9a0" stop-opacity=".75"/><stop offset=".42" stop-color="#ff9440" stop-opacity=".3"/><stop offset=".7" stop-color="#ff6a2a" stop-opacity=".08"/><stop offset="1" stop-color="#ff6a2a" stop-opacity="0"/></radialGradient>
<radialGradient id="disc"><stop offset=".55" stop-color="#0a0b12"/><stop offset=".93" stop-color="#1a1315"/><stop offset="1" stop-color="#5a2c18"/></radialGradient>
<radialGradient id="white"><stop stop-color="#fff"/><stop offset=".22" stop-color="#fff6e0" stop-opacity=".95"/><stop offset=".45" stop-color="#ffc27a" stop-opacity=".5"/><stop offset="1" stop-color="#ff7a3c" stop-opacity="0"/></radialGradient>
</defs><style>{style}</style>
<rect width="{w}" height="{h}" fill="{SKY}"/>
<g stroke-linecap="round" fill="none"><path d="{dust}" stroke="#aebbe0" stroke-width="1.3" opacity=".55"/><path d="{bright}" stroke="#ffe9cc" stroke-width="2.3" opacity=".85"/></g>
<circle cx="{sx}" cy="{sy}" r="{orbit}" fill="none" stroke="#ffc780" stroke-width="1.7" opacity=".3"/>
{copy}
<g class="cloud">{clouds}</g>
<g class="body"><circle cx="{cx}" cy="{cy}" r="{radius * 3.1:.0f}" fill="url(#corona)"/></g>
<g class="star"><g transform="translate({cx} {cy})" stroke-linecap="round" fill="none">{"".join(rays)}</g><path d="{"".join(quiet)}" stroke="#ffb877" stroke-width="2.2" stroke-linecap="round" opacity=".42"/></g>
<g class="body"><circle cx="{cx}" cy="{cy}" r="{radius}" fill="url(#disc)"/><circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="#ffe9c4" stroke-width="2.6"/><circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" stroke="#ffb35c" stroke-width="9" opacity=".3"/></g>
<g class="face">{face}{"".join(months)}</g>
<g class="head"><circle cx="{cx}" cy="{cy - radius - 4}" r="26" fill="url(#white)"/></g>
<g class="swirl"><g transform="translate({cx} {cy})">{"".join(debris)}</g></g>
<g fill="none"><circle class="wave" cx="{cx}" cy="{cy}" r="{far:.0f}" stroke="#fff1d6" stroke-width="5" style="{after(BURST)}"/><circle class="wave" cx="{cx}" cy="{cy}" r="{far * .74:.0f}" stroke="#ff9a5c" stroke-width="9" style="{after(BURST + .18)}"/><circle class="wave" cx="{cx}" cy="{cy}" r="{far * .55:.0f}" stroke="#7fe6d3" stroke-width="4" style="{after(BURST + .4)}"/></g>
<circle class="flash" cx="{cx}" cy="{cy}" r="{far * .62:.0f}" fill="url(#white)"/>
<g class="motto">{slogan}</g>
</svg>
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
