#!/usr/bin/env python3
"""
Commit City 3D — 3-Act Cinematic Loop:
  ACT 1: Cyber-Miner builds your 3D isometric contribution skyline (Jan -> Dec)
  ACT 2: Orbital bombs drop from the sky and blast the buildings into embers
  ACT 3: "BREAK -> REBUILD." flash, embers clear, miner rebuilds again forever

Pure SVG + SMIL/CSS animations (zero JS, 100% GitHub README compatible).
Strictly matched to Sri Sai Sujith's DEVELOPER_OS theme (cyan / sky / purple / emerald).
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import os
import random
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


DEFAULT_USERNAME = "ysujith728"
DEFAULT_OUTPUT = Path("assets/contribution-animation.svg")

COLORS = {
    "bg_0": "#050814",
    "bg_1": "#0a1124",
    "bg_2": "#04070e",
    "topbar": "#0c1220",
    "tab_bg": "#131c31",
    "border": "#1e293b",
    "text_primary": "#f1f5f9",
    "text_muted": "#94a3b8",
    "text_dim": "#64748b",
    "cyan": "#00f2fe",
    "sky": "#38bdf8",
    "indigo": "#818cf8",
    "violet": "#6366f1",
    "purple": "#a855f7",
    "pink": "#ec4899",
    "emerald": "#10b981",
    "mint": "#34d399",
    "amber": "#f59e0b",
    "orange": "#f97316",
    "red": "#ef4444",
}

# 3-face isometric shading per contribution tier (top, left_lit, right_dark, stroke)
TIER_FACES = {
    0: ("#0d1528", "#0a1120", "#070c18", "#1a263e"),  # Empty lot
    1: ("#a5b4fc", "#6366f1", "#3730a3", "#818cf8"),  # Indigo low-rise
    2: ("#7dd3fc", "#0ea5e9", "#0369a1", "#38bdf8"),  # Sky mid-rise
    3: ("#67e8f9", "#06b6d4", "#0e7490", "#00f2fe"),  # Neon cyan high-rise
    4: ("#6ee7b7", "#10b981", "#047857", "#34d399"),  # Emerald spire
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
            "User-Agent": "commit-city-miner-bomb/1.0",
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
    req = urllib.request.Request(url, headers={"User-Agent": "commit-city-miner-bomb/1.0"})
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


def fmt(val: float) -> str:
    s = f"{val:.1f}".rstrip("0").rstrip(".")
    return "0" if s in ("", "-0") else s


def pct(t: float, total: float) -> str:
    return f"{max(0.0, min(1.0, t / total)):.4f}".rstrip("0").rstrip(".") or "0"


def building_height(count: int, max_count: int, level: int) -> float:
    if count <= 0:
        return 0.0
    ratio = math.sqrt(count / max(1, max_count))
    base = 10.0 + ratio * 94.0
    if level == 4:
        base += 10.0
    elif level == 3:
        base += 4.0
    return min(120.0, base)


def build_miner_svg() -> str:
    """Crisp Cyber-Miner Builder Bot with glowing visor, helmet lamp & swinging energy pickaxe."""
    return """
      <!-- Hover Base Shadow -->
      <ellipse cx="0" cy="4" rx="10" ry="3.6" fill="#00f2fe" opacity="0.28" filter="url(#glow-soft)"/>
      <!-- Boots / Legs -->
      <rect x="-5.5" y="-4" width="4.2" height="7" rx="1.4" fill="#1e293b" stroke="#38bdf8" stroke-width="0.6"/>
      <rect x="1.3" y="-4" width="4.2" height="7" rx="1.4" fill="#1e293b" stroke="#38bdf8" stroke-width="0.6"/>
      <!-- Armor Torso -->
      <rect x="-6.5" y="-14.5" width="13" height="11" rx="2.5" fill="#131c31" stroke="#00f2fe" stroke-width="0.9"/>
      <rect x="-2.5" y="-11.5" width="5" height="4" rx="1" fill="#00f2fe" opacity="0.9"/>
      <!-- Helmet & Glowing Visor -->
      <circle cx="0" cy="-19.5" r="5.6" fill="#0f172a" stroke="#f59e0b" stroke-width="1.1"/>
      <rect x="-3.8" y="-21.2" width="7.6" height="3.4" rx="1.4" fill="#00f2fe" filter="url(#glow-soft)"/>
      <!-- Headlamp -->
      <circle cx="0" cy="-24.6" r="2.1" fill="#fbbf24" filter="url(#glow-strong)"/>
      <!-- Swinging Energy Pickaxe / Hammer -->
      <g class="miner-arm" transform="translate(5.5, -12)">
        <line x1="0" y1="0" x2="11" y2="-10" stroke="#e2e8f0" stroke-width="2" stroke-linecap="round"/>
        <path d="M 6 -13 Q 13 -12 15 -4" fill="none" stroke="#00f2fe" stroke-width="2.6" stroke-linecap="round" filter="url(#glow-soft)"/>
        <circle cx="11.5" cy="-10.5" r="1.8" fill="#fbbf24"/>
      </g>
    """


def build_svg(username: str, days: List[ContributionDay], num_cols: int) -> str:
    stats = compute_stats(days)
    max_count = max(1, stats["max_day"])

    width = 980
    height = 424

    # Aerial oblique-isometric basis vectors
    c_x, c_y = 14.0, 2.35
    r_x, r_y = -11.5, 11.2
    fc_x, fc_y = c_x * 0.80, c_y * 0.80
    fr_x, fr_y = r_x * 0.80, r_y * 0.80

    mid_col = (num_cols - 1) / 2.0
    mid_row = 3.0
    center_x = width / 2.0 + 4.0
    center_y = 272.0

    origin_x = center_x - (mid_col * c_x + mid_row * r_x)
    origin_y = center_y - (mid_col * c_y + mid_row * r_y)

    def proj(col: float, row: float) -> Tuple[float, float]:
        return (
            origin_x + col * c_x + row * r_x,
            origin_y + col * c_y + row * r_y,
        )

    def quad_pts(p0, p1, p2, p3) -> str:
        return " ".join(f"{fmt(x)},{fmt(y)}" for x, y in (p0, p1, p2, p3))

    # 3-ACT TIMELINE (18.0s total seamless loop!)
    total_dur = 18.0
    act1_start = 0.4        # Miner starts building at col 0
    act1_build_span = 5.4   # Miner finishes sweeping to col 52 by t = 5.8s
    hold_end = 8.1          #Admire full glowing skyline until t = 8.1s
    act2_start = 8.3        # Orbital bombs begin dropping from sky!
    act2_span = 4.6         # Final bomb detonates ~t = 12.9s + blast fade
    act3_start = 14.6       # "DESTROY? -> REBUILD." mindset card flashes
    act3_end = 17.3         # Clears right before miner restarts at t = 0.4s

    # Platform slab + floating diorama drop shadow & under-glow
    pad = 1.08
    pl_tl = proj(-pad, -pad)
    pl_tr = proj(num_cols - 1 + pad, -pad)
    pl_br = proj(num_cols - 1 + pad, 6 + pad)
    pl_bl = proj(-pad, 6 + pad)
    slab_h = 11.0

    platform_svg = (
        # Floating Island Under-Glow Shadow
        f'<polygon points="{quad_pts((pl_tl[0], pl_tl[1]+26), (pl_tr[0], pl_tr[1]+26), (pl_br[0], pl_br[1]+26), (pl_bl[0], pl_bl[1]+26))}" '
        f'fill="#00f2fe" opacity="0.06" filter="url(#shadow-blur)"/>'
        # Front slab thickness
        f'<polygon points="{quad_pts(pl_bl, pl_br, (pl_br[0], pl_br[1]+slab_h), (pl_bl[0], pl_bl[1]+slab_h))}" '
        f'fill="#091122" stroke="#1e293b" stroke-width="0.9"/>'
        f'<polygon points="{quad_pts(pl_br, pl_tr, (pl_tr[0], pl_tr[1]+slab_h), (pl_br[0], pl_br[1]+slab_h))}" '
        f'fill="#060b16" stroke="#1e293b" stroke-width="0.9"/>'
        # Top glowing platform deck
        f'<polygon points="{quad_pts(pl_tl, pl_tr, pl_br, pl_bl)}" '
        f'fill="#080e1c" stroke="url(#slab-edge)" stroke-width="1.4"/>'
    )

    # Stars
    rng = random.Random(2026)
    stars_svg: List[str] = []
    for _ in range(72):
        sx = rng.uniform(16, width - 16)
        sy = rng.uniform(44, 240)
        sr = rng.choice([0.6, 0.85, 1.1, 1.35])
        sc = rng.choice(["#e2e8f0", "#bae6fd", "#c4b5fd", "#a5f3fc"])
        op = rng.uniform(0.2, 0.72)
        dur = rng.uniform(2.5, 5.8)
        del_t = rng.uniform(0, 4.0)
        stars_svg.append(
            f'<circle cx="{fmt(sx)}" cy="{fmt(sy)}" r="{fmt(sr)}" fill="{sc}" opacity="{fmt(op)}">'
            f'<animate attributeName="opacity" values="{fmt(op*0.18)};{fmt(op)};{fmt(op*0.18)}" '
            f'dur="{fmt(dur)}s" begin="{fmt(del_t)}s" repeatCount="indefinite"/></circle>'
        )

    # Plan bomb strike order: group active columns into ~15 dramatic bombs sweeping across the skyline!
    active_by_col: Dict[int, List[ContributionDay]] = {}
    for d in days:
        if d.count > 0:
            active_by_col.setdefault(d.col, []).append(d)
    active_cols = sorted(active_by_col.keys())

    # Assign each active day a bomb impact time (in chronological sweep order)
    bomb_events: List[dict] = []
    col_impact_time: Dict[int, float] = {}

    if active_cols:
        # Pick up to 15 representative strike columns (always include the peak day column!)
        peak_day_obj = max(days, key=lambda d: d.count)
        n_bombs = min(15, len(active_cols))
        stride = len(active_cols) / n_bombs
        chosen_cols = sorted({active_cols[min(len(active_cols) - 1, int(i * stride))] for i in range(n_bombs)} | {peak_day_obj.col})

        for b_idx, bcol in enumerate(chosen_cols):
            drop_t = act2_start + (b_idx / max(1, len(chosen_cols))) * (act2_span - 0.55)
            fall_dur = 0.52
            impact_t = drop_t + fall_dur
            col_targets = active_by_col.get(bcol, [])
            avg_row = sum(x.row for x in col_targets) / len(col_targets) if col_targets else 3.0
            top_h = max((building_height(x.count, max_count, x.level) for x in col_targets), default=20.0)
            ix, iy = proj(bcol, avg_row)
            bomb_events.append({
                "col": bcol,
                "x": ix,
                "y": iy - top_h * 0.45,
                "base_y": iy,
                "drop_t": drop_t,
                "impact_t": impact_t,
                "is_peak": bcol == peak_day_obj.col,
            })

        # Map EVERY active column to its nearest bomb's impact time so neighboring towers blast together!
        for c in active_cols:
            nearest = min(bomb_events, key=lambda b: abs(b["col"] - c))
            # Tiny stagger outward from bomb epicenter
            col_impact_time[c] = nearest["impact_t"] + abs(nearest["col"] - c) * 0.035

    # Build 3D buildings with ACT 1 Miner-Rise + ACT 2 Bomb-Blast Collapse!
    sorted_days = sorted(days, key=lambda d: (d.col * c_y + d.row * r_y, d.col))
    buildings_svg: List[str] = []
    beams_svg: List[str] = []
    miner_sparks_svg: List[str] = []
    peak_callout = ""

    # Track miner waypoints along active columns (sampled cleanly for smooth hopping!)
    miner_kf: List[Tuple[float, float, float]] = []
    if active_cols:
        first_d = max(active_by_col[active_cols[0]], key=lambda d: d.count)
        fx, fy = proj(first_d.col, first_d.row)
        miner_kf.append((0.0, fx - 28.0, fy))
        miner_kf.append((act1_start, fx, fy))
        for c in active_cols:
            build_t = act1_start + (c / max(1, num_cols - 1)) * act1_build_span
            lead_d = max(active_by_col[c], key=lambda d: d.count)
            mx, my = proj(lead_d.col, lead_d.row)
            miner_kf.append((build_t, mx, my))
            # Emit bright mining build spark burst occasionally
            if c % 3 == 0 or lead_d.level == 4:
                sp_end = min(total_dur, build_t + 0.36)
                miner_sparks_svg.append(
                    f'<circle cx="{fmt(mx)}" cy="{fmt(my - 4)}" r="2.2" fill="#fbbf24" opacity="0">'
                    f'<animate attributeName="r" values="2;2;14;14" '
                    f'keyTimes="0;{pct(build_t, total_dur)};{pct(sp_end, total_dur)};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="0;0;0.9;0;0" '
                    f'keyTimes="0;{pct(max(0, build_t-0.01), total_dur)};{pct(build_t, total_dur)};{pct(sp_end, total_dur)};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
                    f'</circle>'
                )
        # Exit miner right off the side before bombing begins!
        last_x, last_y = miner_kf[-1][1], miner_kf[-1][2]
        miner_kf.append((act1_start + act1_build_span + 0.5, last_x + 42.0, last_y - 10.0))
        miner_kf.append((total_dur, last_x + 42.0, last_y - 10.0))
    else:
        miner_kf = [(0.0, center_x, center_y), (total_dur, center_x, center_y)]

    # Deduplicate non-increasing miner timestamps
    clean_mkf: List[Tuple[float, float, float]] = []
    for mt, mx, my in miner_kf:
        ct = max(0.0, min(total_dur, mt))
        if not clean_mkf or ct > clean_mkf[-1][0] + 0.005:
            clean_mkf.append((ct, mx, my))
    if clean_mkf[-1][0] < total_dur:
        clean_mkf.append((total_dur, clean_mkf[-1][1], clean_mkf[-1][2]))

    miner_times = ";".join(pct(mt, total_dur) for mt, _, _ in clean_mkf)
    miner_vals = ";".join(f"{fmt(mx)} {fmt(my)}" for _, mx, my in clean_mkf)
    miner_vis_times = f"0;{pct(0.15, total_dur)};{pct(act1_start + act1_build_span + 0.35, total_dur)};{pct(act1_start + act1_build_span + 0.65, total_dur)};1"

    for d in sorted_days:
        bx, by = proj(d.col, d.row)
        p_tl = (bx - fc_x/2 - fr_x/2, by - fc_y/2 - fr_y/2)
        p_tr = (bx + fc_x/2 - fr_x/2, by + fc_y/2 - fr_y/2)
        p_br = (bx + fc_x/2 + fr_x/2, by + fc_y/2 + fr_y/2)
        p_bl = (bx - fc_x/2 + fr_x/2, by - fc_y/2 + fr_y/2)
        top_c, left_c, right_c, edge_c = TIER_FACES[d.level]

        if d.count <= 0:
            buildings_svg.append(
                f'<polygon points="{quad_pts(p_tl, p_tr, p_br, p_bl)}" '
                f'fill="{top_c}" stroke="{edge_c}" stroke-width="0.55" opacity="0.88"/>'
            )
            continue

        h = building_height(d.count, max_count, d.level)
        t_tl = (p_tl[0], p_tl[1] - h)
        t_tr = (p_tr[0], p_tr[1] - h)
        t_br = (p_br[0], p_br[1] - h)
        t_bl = (p_bl[0], p_bl[1] - h)

        # Glowing foundation pad permanently anchoring the active lot
        buildings_svg.append(
            f'<polygon points="{quad_pts(p_tl, p_tr, p_br, p_bl)}" '
            f'fill="{left_c}" opacity="0.24" stroke="{edge_c}" stroke-width="0.5"/>'
        )

        # ACT 1: Rise time follows miner smoothly across Jan -> Dec
        rise_s = act1_start + (d.col / max(1, num_cols - 1)) * act1_build_span + (d.row / 7.0) * 0.14
        rise_e = rise_s + 0.52

        # ACT 2: Blast collapse time synced with orbital bomb impact!
        blast_s = col_impact_time.get(d.col, act2_start + act2_span * 0.5)
        blast_e = min(act3_start - 0.1, blast_s + 0.28)

        k_rs = pct(rise_s, total_dur)
        k_ri = pct(rise_s + 0.08, total_dur)
        k_re = pct(rise_e, total_dur)
        k_bs = pct(blast_s, total_dur)
        k_be = pct(blast_e, total_dur)

        # Dual-face lit windows on taller buildings
        windows_svg = ""
        if d.level >= 3 and h >= 26:
            floors = min(7, int(h // 11))
            w_parts: List[str] = []
            for fi in range(1, floors + 1):
                wy = fi * (h / (floors + 1))
                w_parts.append(
                    f'<line x1="{fmt(p_bl[0]+1.1)}" y1="{fmt(p_bl[1]-wy)}" x2="{fmt(p_br[0]-1.1)}" y2="{fmt(p_br[1]-wy)}" '
                    f'stroke="#e0f2fe" stroke-width="0.8" opacity="0.48"/>'
                    f'<line x1="{fmt(p_br[0]+1.0)}" y1="{fmt(p_br[1]-wy)}" x2="{fmt(p_tr[0]-1.0)}" y2="{fmt(p_tr[1]-wy)}" '
                    f'stroke="#7dd3fc" stroke-width="0.65" opacity="0.28"/>'
                )
            windows_svg = "".join(w_parts)

        # Emerald Spire Penthouse Crown, Antenna, Beacon & Atmospheric Light Pillar
        antenna_svg = ""
        glow_filt = ' filter="url(#glow-soft)"' if d.level >= 3 else ""
        if d.level == 4:
            rx = (t_tl[0] + t_tr[0] + t_br[0] + t_bl[0]) / 4.0
            ry = (t_tl[1] + t_tr[1] + t_br[1] + t_bl[1]) / 4.0
            ant_h = 18.0 if d.count == stats["max_day"] else 11.0
            antenna_svg = (
                f'<line x1="{fmt(rx)}" y1="{fmt(ry)}" x2="{fmt(rx)}" y2="{fmt(ry - ant_h)}" '
                f'stroke="{edge_c}" stroke-width="1.1"/>'
                f'<circle cx="{fmt(rx)}" cy="{fmt(ry - ant_h)}" r="2.2" fill="#ffffff" filter="url(#glow-strong)" class="beacon"/>'
            )
            beams_svg.append(
                f'<rect x="{fmt(rx - 3.2)}" y="{fmt(max(44, ry - 70))}" width="6.4" height="{fmt(ry - max(44, ry - 70))}" '
                f'fill="url(#spire-beam)" opacity="0">'
                f'<animate attributeName="opacity" values="0;0;0.34;0.34;0;0" '
                f'keyTimes="0;{k_rs};{k_re};{k_bs};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
                f'</rect>'
            )
            if d.count == stats["max_day"]:
                peak_callout = (
                    f'<g opacity="0">'
                    f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
                    f'keyTimes="0;{k_rs};{k_re};{k_bs};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
                    f'<rect x="{fmt(rx - 44)}" y="{fmt(ry - ant_h - 28)}" width="88" height="20" rx="5" '
                    f'fill="#070c18" fill-opacity="0.92" stroke="{COLORS["mint"]}" stroke-width="1"/>'
                    f'<polygon points="{fmt(rx-32)},{fmt(ry-ant_h-18)} {fmt(rx-28)},{fmt(ry-ant_h-22)} {fmt(rx-24)},{fmt(ry-ant_h-18)} {fmt(rx-28)},{fmt(ry-ant_h-14)}" fill="{COLORS["cyan"]}"/>'
                    f'<text x="{fmt(rx + 6)}" y="{fmt(ry - ant_h - 14.5)}" text-anchor="middle" '
                    f'fill="{COLORS["mint"]}" class="mono" font-size="9.2" font-weight="800">PEAK: {d.count}</text>'
                    f'</g>'
                )

        buildings_svg.append(
            f'<g opacity="0">'
            f'<title>{html.escape(d.date.isoformat())}: {d.count} contribution{"s" if d.count != 1 else ""}</title>'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{k_rs};{k_ri};{k_bs};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="0 {fmt(h)};0 {fmt(h)};0 0;0 0;0 {fmt(h*0.85)};0 {fmt(h*0.85)}" '
            f'keyTimes="0;{k_rs};{k_re};{k_bs};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'<polygon points="{quad_pts(p_bl, p_br, t_br, t_bl)}" fill="{left_c}" stroke="{edge_c}" stroke-width="0.45"/>'
            f'<polygon points="{quad_pts(p_br, p_tr, t_tr, t_br)}" fill="{right_c}" stroke="{edge_c}" stroke-width="0.45"/>'
            f'<polygon points="{quad_pts(t_tl, t_tr, t_br, t_bl)}" fill="{top_c}" stroke="#ffffff" stroke-width="0.4" stroke-opacity="0.68"{glow_filt}/>'
            f'{windows_svg}{antenna_svg}'
            f'</g>'
        )

    # ACT 2: Orbital Falling Bombs + Explosions + Shockwaves + Debris!
    bombs_svg: List[str] = []
    blasts_svg: List[str] = []

    for b in bomb_events:
        bx = b["x"]
        by = b["y"]
        base_y = b["base_y"]
        dt_t = b["drop_t"]
        im_t = b["impact_t"]
        is_pk = b["is_peak"]

        k_d0 = pct(max(0.0, dt_t - 0.01), total_dur)
        k_ds = pct(dt_t, total_dur)
        k_im = pct(im_t, total_dur)
        k_ip = pct(min(total_dur, im_t + 0.012), total_dur)
        bl_end = min(total_dur, im_t + (0.68 if is_pk else 0.50))
        k_be = pct(bl_end, total_dur)

        # Falling Kinetic Bomb with blazing plasma tail
        b_col = COLORS["pink"] if is_pk else COLORS["amber"]
        bombs_svg.append(
            f'<g opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{k_d0};{k_ds};{k_im};{k_ip};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{fmt(bx)} 42;{fmt(bx)} 42;{fmt(bx)} {fmt(by)};{fmt(bx)} {fmt(by)}" '
            f'keyTimes="0;{k_ds};{k_im};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'<line x1="0" y1="-26" x2="0" y2="-3" stroke="{b_col}" stroke-width="{4.2 if is_pk else 3.2}" stroke-linecap="round" opacity="0.88"/>'
            f'<line x1="0" y1="-16" x2="0" y2="-2" stroke="#ffffff" stroke-width="1.5" stroke-linecap="round"/>'
            f'<polygon points="0,4 -4,-4 4,-4" fill="#f8fafc" stroke="{b_col}" stroke-width="0.9"/>'
            f'</g>'
        )

        # Blast Core Flash
        flash_r = 34.0 if is_pk else 24.0
        blasts_svg.append(
            f'<circle cx="{fmt(bx)}" cy="{fmt(base_y - 10)}" r="4" fill="url(#blast-grad)" opacity="0">'
            f'<animate attributeName="r" values="4;4;{fmt(flash_r)};{fmt(flash_r)}" '
            f'keyTimes="0;{k_im};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0;1;0;0" '
            f'keyTimes="0;{pct(max(0.0, im_t-0.01), total_dur)};{k_im};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'</circle>'
        )

        # Expanding Blast Shockwave Ring (elliptical isometric ring!)
        blasts_svg.append(
            f'<ellipse cx="{fmt(bx)}" cy="{fmt(base_y)}" rx="4" ry="2" fill="none" stroke="{b_col}" stroke-width="{2.2 if is_pk else 1.5}" opacity="0">'
            f'<animate attributeName="rx" values="4;4;{fmt(flash_r*1.65)};{fmt(flash_r*1.65)}" '
            f'keyTimes="0;{k_im};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'<animate attributeName="ry" values="2;2;{fmt(flash_r*0.72)};{fmt(flash_r*0.72)}" '
            f'keyTimes="0;{k_im};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0;0;0.95;0;0" '
            f'keyTimes="0;{pct(max(0.0, im_t-0.01), total_dur)};{k_im};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'</ellipse>'
        )

        # Flying Debris Sparks
        for ang in ([30, 75, 115, 155, 225, 315] if is_pk else [55, 125, 235, 305]):
            rad = math.radians(ang)
            dist = 36.0 if is_pk else 24.0
            ex = bx + math.cos(rad) * dist
            ey = base_y - 10 - abs(math.sin(rad)) * dist * 1.1
            blasts_svg.append(
                f'<circle cx="{fmt(bx)}" cy="{fmt(base_y - 10)}" r="{2.2 if is_pk else 1.6}" fill="#fde68a" opacity="0">'
                f'<animate attributeName="cx" values="{fmt(bx)};{fmt(bx)};{fmt(ex)};{fmt(ex)}" '
                f'keyTimes="0;{k_im};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
                f'<animate attributeName="cy" values="{fmt(base_y-10)};{fmt(base_y-10)};{fmt(ey)};{fmt(ey)}" '
                f'keyTimes="0;{k_im};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;0;1;0;0" '
                f'keyTimes="0;{pct(max(0.0, im_t-0.01), total_dur)};{k_im};{k_be};1" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
                f'</circle>'
            )

    # Month labels along front plinth
    month_labels: List[str] = []
    seen_months = set()
    last_mx = -999.0
    for d in sorted(days, key=lambda x: x.date):
        key = (d.date.year, d.date.month)
        if key not in seen_months:
            seen_months.add(key)
            px, py = proj(d.col, 7.65)
            if px - last_mx >= 48:
                month_labels.append(
                    f'<text x="{fmt(px)}" y="{fmt(py)}" fill="{COLORS["text_dim"]}" '
                    f'class="mono" font-size="9" font-weight="700" text-anchor="middle" letter-spacing="0.6">'
                    f'{d.date.strftime("%b").upper()}</text>'
                )
                last_mx = px

    # Phase indicator badge in upper-left sky
    def phase_chip(label: str, color: str, t0: float, t1: float) -> str:
        return (
            f'<g opacity="0">'
            f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
            f'keyTimes="0;{pct(max(0, t0-0.05), total_dur)};{pct(t0, total_dur)};{pct(t1, total_dur)};{pct(min(total_dur, t1+0.12), total_dur)};1" '
            f'dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
            f'<rect x="26" y="54" width="214" height="22" rx="6" fill="#0c1220" fill-opacity="0.88" stroke="{color}" stroke-width="1"/>'
            f'<circle cx="38" cy="65" r="3" fill="{color}"/>'
            f'<text x="48" y="69" fill="{color}" class="mono" font-size="9.6" font-weight="700" letter-spacing="0.7">{label}</text>'
            f'</g>'
        )

    phases_svg = (
        phase_chip("ACT 01 // MINER BUILDING", COLORS["cyan"], 0.1, hold_end)
        + phase_chip("ACT 02 // ORBITAL STRIKE", COLORS["amber"], act2_start - 0.1, act3_start - 0.2)
        + phase_chip("ACT 03 // REBUILD MATRIX", COLORS["purple"], act3_start - 0.1, total_dur - 0.15)
    )

    # ACT 3 Mindset Overlay
    rebuild_overlay = (
        f'<g opacity="0">'
        f'<animate attributeName="opacity" values="0;0;1;1;0;0" '
        f'keyTimes="0;{pct(act3_start-0.1, total_dur)};{pct(act3_start+0.2, total_dur)};{pct(act3_end-0.3, total_dur)};{pct(act3_end, total_dur)};1" '
        f'dur="{fmt(total_dur)}s" repeatCount="indefinite"/>'
        f'<rect x="{fmt(width/2 - 205)}" y="176" width="410" height="66" rx="12" '
        f'fill="#070c18" fill-opacity="0.93" stroke="url(#accent-line)" stroke-width="1.6" filter="url(#glow-soft)"/>'
        f'<text x="{fmt(width/2)}" y="205" text-anchor="middle" fill="{COLORS["cyan"]}" '
        f'class="mono" font-size="16" font-weight="800" letter-spacing="2.2">SHIP → BREAK → REBUILD</text>'
        f'<text x="{fmt(width/2)}" y="226" text-anchor="middle" fill="{COLORS["mint"]}" '
        f'class="mono" font-size="10" font-weight="600" letter-spacing="1.2">'
        f'{stats["total"]:,} COMMITS • {stats["active_days"]} DAYS • ALWAYS SHOWING UP</text>'
        f'</g>'
    )

    legend_x = width - 166
    legend_y = height - 24
    legend_cells = "".join(
        f'<rect x="{fmt(legend_x + 34 + i * 13.5)}" y="{fmt(legend_y - 8)}" width="10" height="10" rx="2" '
        f'fill="{TIER_FACES[i][1]}" stroke="{TIER_FACES[i][3]}" stroke-width="0.6"/>'
        for i in range(5)
    )

    year_span = f"{days[0].date.year}" if days[0].date.year == days[-1].date.year else f"{days[0].date.year}-{days[-1].date.year}"

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Commit City 3D Miner and Orbital Strike for {html.escape(username)}">
  <title>COMMIT_CITY_3D // {html.escape(username)} — Build, Blast, Rebuild</title>
  <defs>
    <linearGradient id="bg-grad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{COLORS['bg_0']}"/>
      <stop offset="52%" stop-color="{COLORS['bg_1']}"/>
      <stop offset="100%" stop-color="{COLORS['bg_2']}"/>
    </linearGradient>

    <linearGradient id="accent-line" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{COLORS['cyan']}"/>
      <stop offset="38%" stop-color="{COLORS['sky']}"/>
      <stop offset="72%" stop-color="{COLORS['purple']}"/>
      <stop offset="100%" stop-color="{COLORS['emerald']}"/>
    </linearGradient>

    <linearGradient id="slab-edge" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{COLORS['violet']}"/>
      <stop offset="48%" stop-color="{COLORS['cyan']}"/>
      <stop offset="100%" stop-color="{COLORS['emerald']}"/>
    </linearGradient>

    <linearGradient id="spire-beam" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0"/>
      <stop offset="100%" stop-color="#34d399" stop-opacity="0.82"/>
    </linearGradient>

    <radialGradient id="blast-grad" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="1"/>
      <stop offset="35%" stop-color="#fbbf24" stop-opacity="0.92"/>
      <stop offset="70%" stop-color="#f97316" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#ef4444" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="sky-glow-cyan" cx="30%" cy="62%" r="48%">
      <stop offset="0%" stop-color="#0284c7" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#050814" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="sky-glow-purple" cx="72%" cy="56%" r="46%">
      <stop offset="0%" stop-color="#7c3aed" stop-opacity="0.18"/>
      <stop offset="100%" stop-color="#050814" stop-opacity="0"/>
    </radialGradient>

    <pattern id="bg-grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="#1e293b" stroke-width="0.55" opacity="0.22"/>
    </pattern>

    <filter id="glow-strong" x="-80%" y="-80%" width="260%" height="260%">
      <feGaussianBlur stdDeviation="2.6" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>

    <filter id="glow-soft" x="-30%" y="-30%" width="160%" height="160%">
      <feGaussianBlur stdDeviation="1.4" result="blur"/>
      <feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge>
    </filter>

    <filter id="shadow-blur" x="-20%" y="-20%" width="140%" height="160%">
      <feGaussianBlur stdDeviation="12"/>
    </filter>

    <clipPath id="frame-clip">
      <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="12"/>
    </clipPath>
  </defs>

  <style>
    .mono {{ font-family: 'Fira Code', 'Cascadia Code', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }}
    @keyframes pulse-live {{ 0%, 100% {{ opacity: 0.4; }} 50% {{ opacity: 1; }} }}
    @keyframes beacon-blink {{ 0%, 100% {{ opacity: 0.4; }} 50% {{ opacity: 1; }} }}
    @keyframes swing-pick {{
      0%, 100% {{ transform: rotate(-28deg); }}
      50% {{ transform: rotate(32deg); }}
    }}
    .live-dot {{ animation: pulse-live 1.6s ease-in-out infinite; }}
    .beacon {{ animation: beacon-blink 1.4s ease-in-out infinite; }}
    .miner-arm {{ transform-box: fill-box; transform-origin: 0% 100%; animation: swing-pick 0.28s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#frame-clip)">
    <!-- Night Sky & Ambient Nebula -->
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#bg-grad)"/>
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#sky-glow-cyan)"/>
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#sky-glow-purple)"/>
    <rect x="2" y="2" width="{width - 4}" height="{height - 4}" fill="url(#bg-grid)"/>
    <g id="stars">{"".join(stars_svg)}</g>

    <!-- Terminal-Style Top Bar -->
    <rect x="2" y="2" width="{width - 4}" height="38" fill="{COLORS['topbar']}"/>
    <line x1="2" y1="40" x2="{width - 2}" y2="40" stroke="{COLORS['border']}" stroke-width="1"/>
    <path d="M 16 3 L {width - 16} 3" stroke="url(#accent-line)" stroke-width="2.2" stroke-linecap="round"/>
    <circle cx="24" cy="21" r="5.5" fill="#ef4444"/>
    <circle cx="42" cy="21" r="5.5" fill="#f59e0b"/>
    <circle cx="60" cy="21" r="5.5" fill="#10b981"/>

    <rect x="86" y="9" width="440" height="24" rx="6" fill="{COLORS['tab_bg']}" stroke="{COLORS['border']}" stroke-width="0.9"/>
    <text x="306" y="25" fill="{COLORS['text_muted']}" class="mono" font-size="11" text-anchor="middle" font-weight="600" letter-spacing="0.5">
      sujith@core — COMMIT_CITY_3D // <tspan fill="{COLORS['cyan']}">{year_span}</tspan>
    </text>

    <!-- Right-Aligned Telemetry HUD -->
    <g class="mono" font-size="10.4" text-anchor="end">
      <circle cx="{width - 398}" cy="21" r="3.4" fill="{COLORS['emerald']}" class="live-dot"/>
      <text x="{width - 290}" y="25" fill="{COLORS['cyan']}" font-weight="700">COMMITS: {stats['total']:,}</text>
      <text x="{width - 166}" y="25" fill="{COLORS['sky']}" font-weight="700">STREAK: {stats['longest_streak']}D</text>
      <text x="{width - 24}" y="25" fill="{COLORS['mint']}" font-weight="700">SPIRES: {stats['spires']} • MAX {stats['max_day']}</text>
    </g>

    <!-- Live Act Indicator Badge -->
    {phases_svg}

    <!-- Atmospheric Light Pillars behind Emerald Spires -->
    <g id="spire-beams">{"".join(beams_svg)}</g>

    <!-- Floating 3D Isometric Platform -->
    <g id="platform">{platform_svg}</g>

    <!-- Painter's-Order 3D Skyline -->
    <g id="city-skyline">{"".join(buildings_svg)}</g>

    <!-- Peak Spire Callout -->
    {peak_callout}

    <!-- ACT 1: Mining Build Sparks & Cyber-Miner Bot -->
    <g id="miner-sparks">{"".join(miner_sparks_svg)}</g>
    <g id="cyber-miner" opacity="0">
      <animate attributeName="opacity" values="0;1;1;0;0" keyTimes="{miner_vis_times}" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>
      <animateTransform attributeName="transform" type="translate" values="{miner_vals}" keyTimes="{miner_times}" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>
      {build_miner_svg()}
    </g>

    <!-- ACT 2: Orbital Falling Bombs & Explosions -->
    <g id="falling-bombs" filter="url(#glow-soft)">{"".join(bombs_svg)}</g>
    <g id="blast-effects">{"".join(blasts_svg)}</g>

    <!-- ACT 3: SHIP -> BREAK -> REBUILD Mindset Card -->
    {rebuild_overlay}

    <!-- Diagonal Month Labels -->
    <g id="months">{"".join(month_labels)}</g>

    <!-- Footer Legend -->
    <text x="26" y="{fmt(legend_y)}" fill="{COLORS['text_dim']}" class="mono" font-size="9.5" font-weight="600">
      BUILD → BLAST → REBUILD • @{html.escape(username)} • {stats['active_days']} ACTIVE DAYS • PEAK {stats['max_day']} ({html.escape(stats['peak_date'])})
    </text>
    <text x="{fmt(legend_x)}" y="{fmt(legend_y)}" fill="{COLORS['text_dim']}" class="mono" font-size="9.5">Less</text>
    {legend_cells}
    <text x="{fmt(legend_x + 106)}" y="{fmt(legend_y)}" fill="{COLORS['text_dim']}" class="mono" font-size="9.5">More</text>

    <!-- Cycle Progress Bar -->
    <rect x="26" y="{height - 12}" width="{width - 52}" height="2.8" rx="1.4" fill="#131c31"/>
    <rect x="26" y="{height - 12}" width="0" height="2.8" rx="1.4" fill="url(#accent-line)">
      <animate attributeName="width" values="0;{width - 52}" dur="{fmt(total_dur)}s" repeatCount="indefinite"/>
    </rect>
  </g>

  <rect x="2" y="2" width="{width - 4}" height="{height - 4}" rx="12" fill="none" stroke="{COLORS['border']}" stroke-width="1.5"/>
</svg>
"""
    return svg


def main() -> int:
    username = os.environ.get("GITHUB_USERNAME", DEFAULT_USERNAME).strip() or DEFAULT_USERNAME
    output_path = Path(os.environ.get("OUTPUT_PATH", str(DEFAULT_OUTPUT)))
    token = os.environ.get("GITHUB_TOKEN", "").strip()

    days: Optional[List[ContributionDay]] = None
    if token:
        print(f"[info] Fetching contributions for '{username}' via GitHub GraphQL API...")
        days = fetch_via_graphql(username, token)
    if not days:
        print(f"[info] Fetching contributions for '{username}' via public contributions API...")
        days = fetch_via_public_api(username)

    days, num_cols = assign_grid_coordinates(days)
    normalize_levels(days)
    stats = compute_stats(days)

    svg = build_svg(username, days, num_cols)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(svg, encoding="utf-8")

    size_kb = output_path.stat().st_size / 1024.0
    print(
        f"[ok] Generated 3-ACT COMMIT_CITY_3D {output_path} ({size_kb:.1f} KB) | "
        f"{stats['total']} commits, {stats['active_days']} active days, "
        f"{stats['spires']} spires, max {stats['max_day']} ({stats['peak_date']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
