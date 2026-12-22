#!/usr/bin/env python3
"""
Generates Seanix's clean, compact Aurora Frost Glass profile SVG (v6):
- Exact interlocking hexagonal SX brand logo
- Seanix @SeanixReal / Computer Engineering
- Top-right: Real live GitHub contribution boxes (34 weeks, pastel pink -> lavender -> sky blue)
- Bottom-left: Clean 4x2 tech stack pills with REAL official brand vector logos (no heading)
- Bottom-right: Real live contribution count, repo count & 12-month sparkline (no heading, no clutter)
- Flowing CSS-animated snowflakes (auto-enabled in Dec & Jan)

Zero third-party dependencies (pure Python 3 stdlib).
"""

import argparse
import datetime
import json
import math
import os
import random
import re
import urllib.request
from pathlib import Path

USERNAME = os.getenv("GITHUB_USERNAME", "SeanixReal")
OUT_DIR = Path(os.getenv("OUTPUT_DIR", "assets"))
CARD_FILENAME = "aurora-frost-v6.svg"

# "auto" = snows in December & January | "on" = always | "off" = never
SNOW_MODE = os.getenv("SNOW_MODE", "auto").strip().lower()

W, H = 970, 276

# Frosted pastel pink -> lavender -> sky-blue contribution box palette
HEATMAP_COLORS = [
    "rgba(255,255,255,0.62)",  # level 0 (empty)
    "#fbd5e8",                 # level 1 (soft blush pink)
    "#f5a8d4",                 # level 2 (cotton candy pink)
    "#b7a4f7",                 # level 3 (pastel lavender)
    "#5ec2ff",                 # level 4 (sky cyan blue)
]


def should_snow() -> bool:
    if SNOW_MODE in ("on", "true", "1", "yes"):
        return True
    if SNOW_MODE in ("off", "false", "0", "no"):
        return False
    return datetime.datetime.now(datetime.timezone.utc).month in (12, 1)


def fetch_github_stats(username: str, token: str):
    query = """
    query($login: String!) {
      user(login: $login) {
        repositories(privacy: PUBLIC, ownerAffiliations: OWNER) {
          totalCount
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionCount
              }
            }
          }
        }
      }
    }
    """
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "SeanixReal-Profile-README-Bot",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")

    user = data["data"]["user"]
    total_repos = user["repositories"]["totalCount"]
    cal = user["contributionsCollection"]["contributionCalendar"]
    total_contribs = cal["totalContributions"]

    weeks_days = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    weekly = [sum(days) for days in weeks_days]
    buckets = 12
    points = []
    if len(weekly) >= buckets:
        step = len(weekly) / buckets
        for i in range(buckets):
            chunk = weekly[int(i * step) : max(int(i * step) + 1, int((i + 1) * step))]
            points.append(sum(chunk) / len(chunk))
    else:
        points = weekly or [1, 2, 1, 3, 2, 4]

    return total_contribs, total_repos, points, weeks_days


def make_demo_weeks():
    rng = random.Random(2026)
    weeks = []
    for _ in range(34):
        days = []
        for _ in range(7):
            roll = rng.random()
            if roll < 0.16:
                days.append(0)
            elif roll < 0.44:
                days.append(rng.randint(1, 3))
            elif roll < 0.72:
                days.append(rng.randint(4, 8))
            elif roll < 0.90:
                days.append(rng.randint(9, 14))
            else:
                days.append(rng.randint(15, 28))
        weeks.append(days)
    return weeks


def build_contrib_boxes(weeks_days) -> str:
    """Render real last 34 weeks x 7 days as pastel GitHub-style heatmap boxes."""
    num_weeks = 34
    recent = weeks_days[-num_weeks:] if len(weeks_days) >= num_weeks else weeks_days
    all_counts = [c for w in recent for c in w if c > 0]
    if all_counts:
        sorted_c = sorted(all_counts)
        q1 = sorted_c[int(len(sorted_c) * 0.25)]
        q2 = sorted_c[int(len(sorted_c) * 0.55)]
        q3 = sorted_c[int(len(sorted_c) * 0.82)]
    else:
        q1, q2, q3 = 1, 3, 7

    def level(c: int) -> int:
        if c <= 0:
            return 0
        if c <= q1:
            return 1
        if c <= q2:
            return 2
        if c <= q3:
            return 3
        return 4

    cell = 7.4
    gap = 2.6
    step = cell + gap
    grid_w = len(recent) * step - gap
    grid_h = 7 * step - gap

    # Centered inside top-right frosted tray x:504..880 (w=376), y:46..132 (h=86)
    start_x = 504 + (376 - grid_w) / 2.0
    start_y = 46 + (86 - grid_h) / 2.0

    rects = []
    for wi, days in enumerate(recent):
        x = start_x + wi * step
        for di, count in enumerate(days[:7]):
            y = start_y + di * step
            lvl = level(count)
            fill = HEATMAP_COLORS[lvl]
            stroke = "rgba(218,226,238,0.68)" if lvl == 0 else "rgba(255,255,255,0.45)"
            rects.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.1" fill="{fill}" stroke="{stroke}" stroke-width="0.5"/>'
            )

    return "\n      ".join(rects)


def smooth_sparkline_paths(values, x0, y0, width, height):
    n = len(values)
    vmin = min(values)
    vmax = max(values)
    span = max(vmax - vmin, 1.0)

    pts = []
    for i, v in enumerate(values):
        x = x0 + (i / max(n - 1, 1)) * width
        norm = (v - vmin) / span
        y = y0 + height * (0.86 - norm * 0.72)
        pts.append((x, y))

    d_line = [f"M {pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(n - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
        cp1x = p1[0] + (p2[0] - p0[0]) / 6.0
        cp1y = p1[1] + (p2[1] - p0[1]) / 6.0
        cp2x = p2[0] - (p3[0] - p1[0]) / 6.0
        cp2y = p2[1] - (p3[1] - p1[1]) / 6.0
        d_line.append(f"C {cp1x:.1f} {cp1y:.1f}, {cp2x:.1f} {cp2y:.1f}, {p2[0]:.1f} {p2[1]:.1f}")

    line_path = " ".join(d_line)
    area_path = f"{line_path} L {pts[-1][0]:.1f} {y0 + height:.1f} L {pts[0][0]:.1f} {y0 + height:.1f} Z"
    return line_path, area_path


def tech_logo_svg(key: str, cx: float, cy: float) -> str:
    """Crisp real official vector brand icons centered at (cx, cy) within ~14x14 px."""
    if key == "ts":
        return (
            f'<g transform="translate({cx - 7:.1f},{cy - 7:.1f})">'
            f'<rect width="14" height="14" rx="2.6" fill="#3178C6"/>'
            f'<text x="12.4" y="11.4" text-anchor="end" font-size="7.6" font-weight="800" fill="#ffffff" letter-spacing="-0.3">TS</text>'
            f'</g>'
        )
    if key == "react":
        return (
            f'<g transform="translate({cx:.1f},{cy:.1f})" fill="none" stroke="#00A8E8" stroke-width="1.15">'
            f'<ellipse rx="6.8" ry="2.6"/>'
            f'<ellipse rx="6.8" ry="2.6" transform="rotate(60)"/>'
            f'<ellipse rx="6.8" ry="2.6" transform="rotate(120)"/>'
            f'<circle r="1.45" fill="#00A8E8" stroke="none"/>'
            f'</g>'
        )
    if key == "nextjs":
        return (
            f'<g transform="translate({cx:.1f},{cy:.1f})">'
            f'<circle r="7" fill="#0F172A"/>'
            f'<path d="M-2.7 3.2 V-3.2 L3.1 4.2" fill="none" stroke="#FFFFFF" stroke-width="1.45" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<line x1="2.7" y1="-3.2" x2="2.7" y2="1.3" stroke="#FFFFFF" stroke-width="1.45" stroke-linecap="round"/>'
            f'</g>'
        )
    if key == "astro":
        return (
            f'<g transform="translate({cx:.1f},{cy:.1f})">'
            f'<path d="M0 -6.8 L4.7 4.2 L2.1 4.2 L0 -1.3 L-2.1 4.2 L-4.7 4.2 Z" fill="#1E1B4B"/>'
            f'<path d="M-1.5 4.2 Q0 7.5 1.5 4.2 Q0 5.4 -1.5 4.2 Z" fill="#FF5D01"/>'
            f'</g>'
        )
    if key == "csharp":
        return (
            f'<g transform="translate({cx:.1f},{cy:.1f})">'
            f'<polygon points="0,-7 6.1,-3.5 6.1,3.5 0,7 -6.1,3.5 -6.1,-3.5" fill="#7C3AED"/>'
            f'<text x="0" y="2.8" text-anchor="middle" font-size="7.1" font-weight="800" fill="#FFFFFF" letter-spacing="-0.4">C#</text>'
            f'</g>'
        )
    if key == "c":
        return (
            f'<g transform="translate({cx:.1f},{cy:.1f})">'
            f'<polygon points="0,-7 6.1,-3.5 6.1,3.5 0,7 -6.1,3.5 -6.1,-3.5" fill="#00599C"/>'
            f'<path d="M2.6 -1.6 A3.2 3.2 0 1 0 2.6 1.6" fill="none" stroke="#FFFFFF" stroke-width="1.75" stroke-linecap="round"/>'
            f'</g>'
        )
    if key == "python":
        return (
            f'<g transform="translate({cx:.1f},{cy:.1f}) scale(0.95)">'
            f'<path d="M-0.2 -6.8 C-3.4 -6.8 -3.6 -5.4 -3.6 -3.8 V-2.2 H0.4 V-1.4 H-4.8 C-6.4 -1.4 -7.0 -0.2 -7.0 1.4 C-7.0 3.0 -6.4 4.2 -4.8 4.2 H-3.6 V2.4 C-3.6 0.8 -2.3 -0.5 -0.7 -0.5 H2.4 C3.3 -0.5 3.9 -1.2 3.9 -2.1 V-4.8 C3.9 -6.0 2.6 -6.8 -0.2 -6.8 Z" fill="#3776AB"/>'
            f'<path d="M0.2 6.8 C3.4 6.8 3.6 5.4 3.6 3.8 V2.2 H-0.4 V1.4 H4.8 C6.4 1.4 7.0 0.2 7.0 -1.4 C7.0 -3.0 6.4 -4.2 4.8 -4.2 H3.6 V-2.4 C3.6 -0.8 2.3 0.5 0.7 0.5 H-2.4 C-3.3 0.5 -3.9 1.2 -3.9 2.1 V4.8 C-3.9 6.0 -2.6 6.8 0.2 6.8 Z" fill="#FFD43B"/>'
            f'<circle cx="-1.8" cy="-4.6" r="0.85" fill="#FFFFFF"/>'
            f'<circle cx="1.8" cy="4.6" r="0.85" fill="#FFFFFF"/>'
            f'</g>'
        )
    # SQL cylinder database icon
    return (
        f'<g transform="translate({cx:.1f},{cy:.1f})" fill="none" stroke="#F59E0B" stroke-width="1.35">'
        f'<ellipse cx="0" cy="-4.2" rx="5.6" ry="2.2" fill="#FEF3C7"/>'
        f'<path d="M-5.6 -4.2 V4.2 A5.6 2.2 0 0 0 5.6 4.2 V-4.2" fill="#FFFBEB"/>'
        f'<path d="M-5.6 0 A5.6 2.2 0 0 0 5.6 0"/>'
        f'</g>'
    )


def build_tech_chips() -> str:
    """Render 4x2 tech stack pills with real official logos inside bottom-left panel (x:90..484, y:148..232)."""
    rows = [
        [("TypeScript", "ts", 104), ("React", "react", 74), ("Next.js", "nextjs", 84), ("Astro", "astro", 74)],
        [("C#", "csharp", 62), ("C", "c", 54), ("Python", "python", 84), ("SQL", "sql", 68)],
    ]
    chip_h = 30
    gap_x = 9
    gap_y = 9
    total_h = chip_h * 2 + gap_y
    y0 = 148 + (84 - total_h) / 2.0

    elems = []
    for ri, row in enumerate(rows):
        row_w = sum(w for _, _, w in row) + gap_x * (len(row) - 1)
        x = 90 + (394 - row_w) / 2.0
        y = y0 + ri * (chip_h + gap_y)
        for label, key, cw in row:
            elems.append(
                f'<g>'
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cw}" height="{chip_h}" rx="10" fill="rgba(255,255,255,0.90)" stroke="rgba(218,226,238,0.90)" stroke-width="1"/>'
                f'{tech_logo_svg(key, x + 15.5, y + chip_h / 2.0)}'
                f'<text x="{x + 28:.1f}" y="{y + 19.6:.1f}" font-size="12.4" font-weight="600" fill="#1e293b">{label}</text>'
                f'</g>'
            )
            x += cw + gap_x
    return "\n    ".join(elems)


def make_crystal_arms(r):
    arms = []
    for a_deg in (0, 60, 120):
        ang = math.radians(a_deg)
        dx, dy = math.cos(ang) * r, math.sin(ang) * r
        arms.append(f'<line x1="{-dx:.1f}" y1="{-dy:.1f}" x2="{dx:.1f}" y2="{dy:.1f}"/>')
        for sign in (-1, 1):
            bx, by = sign * dx * 0.58, sign * dy * 0.58
            for side in (-1, 1):
                ba = ang + side * math.radians(48)
                ex = bx - sign * math.cos(ba) * r * 0.30
                ey = by - sign * math.sin(ba) * r * 0.30
                arms.append(f'<line x1="{bx:.1f}" y1="{by:.1f}" x2="{ex:.1f}" y2="{ey:.1f}"/>')
    return "".join(arms)


def build_snowflakes_svg(enabled: bool):
    if not enabled:
        return "", ""

    rng = random.Random(20261222)
    css = """
      @keyframes fall {
        0%   { transform: translateY(0px); opacity: 0; }
        8%   { opacity: 1; }
        90%  { opacity: 1; }
        100% { transform: translateY(316px); opacity: 0; }
      }
      @keyframes sway {
        0%   { transform: translateX(-8px); }
        100% { transform: translateX(8px); }
      }
      @keyframes spin {
        0%   { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
      }
    """

    elems = []
    for i in range(16):
        if i < 11:
            x = rng.choice([rng.uniform(12, 56), rng.uniform(914, 958)])
            alpha = round(rng.uniform(0.60, 0.92), 2)
        else:
            x = rng.uniform(140, 840)
            alpha = round(rng.uniform(0.26, 0.44), 2)

        r = round(rng.uniform(4.2, 7.8), 1)
        dur = round(rng.uniform(5.8, 9.0), 2)
        delay = round(-rng.uniform(0.0, dur), 2)
        sway_dur = round(dur * 0.62, 2)
        arms = make_crystal_arms(r)
        elems.append(
            f'<g transform="translate({x:.1f}, -18)">'
            f'<g style="animation: fall {dur}s linear {delay}s infinite;">'
            f'<g style="animation: sway {sway_dur}s ease-in-out {delay}s infinite alternate;" opacity="{alpha}" stroke="#ffffff" stroke-width="{max(1.0, r*0.2):.2f}" stroke-linecap="round">'
            f'<g style="animation: spin {dur*1.7:.2f}s linear infinite;">{arms}</g>'
            f'</g></g></g>'
        )

    for _ in range(38):
        x = rng.uniform(8, W - 8)
        r = round(rng.uniform(1.3, 3.4), 1)
        alpha = round(rng.uniform(0.45, 0.88) if (x < 68 or x > 902) else rng.uniform(0.24, 0.45), 2)
        dur = round(rng.uniform(4.5, 8.6), 2)
        delay = round(-rng.uniform(0.0, dur), 2)
        sway_dur = round(dur * 0.65, 2)
        elems.append(
            f'<g transform="translate({x:.1f}, -10)">'
            f'<g style="animation: fall {dur}s linear {delay}s infinite;">'
            f'<circle cx="0" cy="0" r="{r}" fill="#ffffff" opacity="{alpha}" style="animation: sway {sway_dur}s ease-in-out {delay}s infinite alternate;"/>'
            f'</g></g>'
        )

    return css, "\n    ".join(elems)


def render_card_svg(contribs: int, repos: int, spark_points, weeks_days, snow_enabled: bool) -> str:
    line_path, area_path = smooth_sparkline_paths(spark_points, 718, 168, 140, 44)
    contrib_boxes = build_contrib_boxes(weeks_days)
    tech_chips = build_tech_chips()
    snow_css, snow_elems = build_snowflakes_svg(snow_enabled)

    contribs_str = f"{contribs:,}"
    repos_label = f"{repos} repo" if repos == 1 else f"{repos} repos"
    label_x = 528 + len(contribs_str) * 18.8 + (2 if "," in contribs_str else 10)
    if contribs < 1000:
        label_x -= 4

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Seanix — Computer Engineering ({contribs_str} contributions, {repos_label})">
  <defs>
    <clipPath id="outerClip">
      <rect x="0" y="0" width="{W}" height="{H}" rx="18" ry="18"/>
    </clipPath>

    <!-- Dreamy pastel pink & sky-blue aurora mesh -->
    <linearGradient id="baseBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffd1e6"/>
      <stop offset="35%" stop-color="#f5f3ff"/>
      <stop offset="68%" stop-color="#f0f9ff"/>
      <stop offset="100%" stop-color="#c4e4ff"/>
    </linearGradient>
    <radialGradient id="blobPink" cx="8%" cy="18%" r="44%">
      <stop offset="0%" stop-color="#ff9ece" stop-opacity="0.92"/>
      <stop offset="55%" stop-color="#fbcfe8" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#fbcfe8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="blobSky" cx="92%" cy="22%" r="44%">
      <stop offset="0%" stop-color="#7dd3fc" stop-opacity="0.88"/>
      <stop offset="55%" stop-color="#bae6fd" stop-opacity="0.44"/>
      <stop offset="100%" stop-color="#bae6fd" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="blobBlueBL" cx="10%" cy="94%" r="36%">
      <stop offset="0%" stop-color="#93c5fd" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#93c5fd" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="blobLavBR" cx="88%" cy="90%" r="36%">
      <stop offset="0%" stop-color="#c4b5fd" stop-opacity="0.62"/>
      <stop offset="100%" stop-color="#c4b5fd" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="blobPearl" cx="50%" cy="22%" r="38%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.82"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </radialGradient>

    <!-- Frosted glass surfaces -->
    <linearGradient id="mainGlass" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.75"/>
      <stop offset="52%" stop-color="#ffffff" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#f8fbff" stop-opacity="0.67"/>
    </linearGradient>
    <linearGradient id="subGlass" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0.52"/>
    </linearGradient>

    <!-- Personal brand pink -> lavender -> sky-blue gradients -->
    <linearGradient id="sxGrad" gradientUnits="userSpaceOnUse" x1="6" y1="8" x2="48" y2="48">
      <stop offset="0%" stop-color="#f38dc3"/>
      <stop offset="50%" stop-color="#b4a0f2"/>
      <stop offset="100%" stop-color="#6ecdf8"/>
    </linearGradient>
    <linearGradient id="statGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#f472b6"/>
      <stop offset="52%" stop-color="#93a5ff"/>
      <stop offset="100%" stop-color="#5cc2ff"/>
    </linearGradient>
    <linearGradient id="waveStroke" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#f472b6"/>
      <stop offset="52%" stop-color="#a78bfa"/>
      <stop offset="100%" stop-color="#38bdf8"/>
    </linearGradient>
    <linearGradient id="waveFill" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#c4b5fd" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#bae6fd" stop-opacity="0.02"/>
    </linearGradient>

    <!-- Soft ambient glass shadows -->
    <filter id="cardShadow" x="-8%" y="-12%" width="116%" height="132%">
      <feDropShadow dx="0" dy="9" stdDeviation="13" flood-color="#8b9fd9" flood-opacity="0.18"/>
      <feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="#f4a8d0" flood-opacity="0.12"/>
    </filter>
    <filter id="softShadow" x="-8%" y="-14%" width="116%" height="138%">
      <feDropShadow dx="0" dy="4" stdDeviation="7" flood-color="#94a3b8" flood-opacity="0.12"/>
    </filter>

    <style>
      text {{
        font-family: 'Inter', 'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif;
      }}
      {snow_css}
    </style>
  </defs>

  <g clip-path="url(#outerClip)">
    <!-- Aurora Mesh Backdrop -->
    <rect x="0" y="0" width="{W}" height="{H}" fill="url(#baseBg)"/>
    <rect x="0" y="0" width="{W}" height="{H}" fill="url(#blobPink)"/>
    <rect x="0" y="0" width="{W}" height="{H}" fill="url(#blobSky)"/>
    <rect x="0" y="0" width="{W}" height="{H}" fill="url(#blobBlueBL)"/>
    <rect x="0" y="0" width="{W}" height="{H}" fill="url(#blobLavBR)"/>
    <rect x="0" y="0" width="{W}" height="{H}" fill="url(#blobPearl)"/>

    <!-- Main Frosted Glass Card -->
    <g filter="url(#cardShadow)">
      <rect x="64" y="24" width="842" height="228" rx="22" fill="url(#mainGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.6"/>
    </g>
    <rect x="65.5" y="25.5" width="839" height="225" rx="20.5" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="0.9"/>

    <!-- Glossy Frosted Squircle with Exact Seamless Fused Hexagonal SX Logo -->
    <g filter="url(#softShadow)">
      <rect x="90" y="53" width="72" height="72" rx="19" fill="rgba(255,255,255,0.92)" stroke="rgba(255,255,255,1)" stroke-width="1.6"/>
    </g>
    <ellipse cx="146" cy="68" rx="6" ry="4" fill="#ffffff" opacity="0.88"/>
    <g transform="translate(97.5, 59.5) scale(1.06)" fill="url(#sxGrad)">
      <path d="M28.95 21.50 L28.95 14.10 L17.50 7.23 L6.05 14.10 L6.05 23.60 L25.05 35.10 L25.05 39.70 L17.50 44.23 L9.95 39.70 L9.95 33.20 L6.05 33.20 L6.05 41.90 L17.50 48.77 L28.95 41.90 L28.95 32.90 L9.95 21.40 L9.95 16.30 L17.50 11.77 L25.05 16.30 L25.05 21.50 Z"/>
      <path d="M25.05 15.20 L25.05 23.60 L44.05 35.10 L44.05 42.56 L37.00 38.33 L35.00 41.67 L47.95 49.44 L47.95 32.90 L28.95 21.40 L28.95 15.20 Z"/>
      <path d="M37.00 17.67 L44.05 13.44 L44.05 21.40 L35.49 26.58 L37.51 29.92 L47.95 23.60 L47.95 6.56 L35.00 14.33 Z"/>
    </g>

    <!-- Identity -->
    <text x="182" y="87" font-size="34" font-weight="800" fill="#0f172a" letter-spacing="-0.8">Seanix</text>
    <text x="294" y="86" font-size="18.5" font-weight="500" fill="#64748b">@SeanixReal</text>
    <text x="182" y="113" font-size="14.5" font-weight="500" fill="#475569">Computer Engineering</text>

    <!-- Top-Right: Real Live Pastel GitHub Contribution Boxes (last 34 weeks) -->
    <g filter="url(#softShadow)">
      <rect x="504" y="46" width="376" height="86" rx="15" fill="url(#subGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.2"/>
    </g>
    <g>
      {contrib_boxes}
    </g>

    <!-- Bottom-Left: Real Brand Logos Tech Stack (no heading) -->
    <g filter="url(#softShadow)">
      <rect x="90" y="148" width="394" height="84" rx="15" fill="url(#subGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.2"/>
    </g>
    {tech_chips}

    <!-- Bottom-Right: Live Contributions, Repos & Sparkline (no heading, no clutter) -->
    <g filter="url(#softShadow)">
      <rect x="504" y="148" width="376" height="84" rx="15" fill="url(#subGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.2"/>
    </g>
    <text x="528" y="201" font-size="33" font-weight="800" fill="url(#statGrad)" letter-spacing="-0.9">{contribs_str}</text>
    <text x="{label_x:.1f}" y="187" font-size="12.2" font-weight="500" fill="#64748b">contributions</text>
    <text x="{label_x:.1f}" y="202" font-size="12.2" font-weight="600" fill="#475569">{repos_label}</text>

    <path d="{area_path}" fill="url(#waveFill)"/>
    <path d="{line_path}" fill="none" stroke="url(#waveStroke)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>

    <!-- Dynamic Flowing Snowflakes -->
    {snow_elems}
  </g>
</svg>
'''


def fetch_komarev_views(username: str, fallback: int = 896) -> int:
    """Read real view count from Komarev without incrementing it (pixel tracker counts real visits)."""
    # Try parsing the existing badge file first as a safe fallback
    existing = OUT_DIR / "btn-views-dark.svg"
    if existing.exists():
        m_old = re.search(r">([0-9,]+)\s+views<", existing.read_text(encoding="utf-8"))
        if m_old:
            fallback = int(m_old.group(1).replace(",", ""))
    try:
        url = f"https://komarev.com/ghpvc/?username={username.lower()}&style=flat"
        req = urllib.request.Request(url, headers={"User-Agent": "SeanixReal-Profile-README-Bot"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            svg = resp.read().decode("utf-8", errors="ignore")
        nums = re.findall(r">(\d+)<", svg)
        if nums:
            return int(nums[-1])
    except Exception as e:
        print(f"Komarev fetch failed ({e}); keeping fallback count {fallback}.")
    return fallback


def render_views_pill(count: int, dark: bool) -> str:
    txt_label = f"{count:,} views"
    w = max(92, int(len(txt_label) * 6.8 + 42))
    if dark:
        bg1, bg2 = "#1c1b29", "#151a28"
        rim_a, rim_b = "#f9a8d4", "#93c5fd"
        txt = "#cbd5e1"
        ico = "#b4a0f2"
        stroke_op = "0.42"
        sheen = "rgba(255,255,255,0.06)"
    else:
        bg1, bg2 = "#faf7ff", "#f1f5f9"
        rim_a, rim_b = "#f5d0fe", "#bae6fd"
        txt = "#475569"
        ico = "#7c3aed"
        stroke_op = "0.85"
        sheen = "rgba(255,255,255,0.75)"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 26" width="{w}" height="26" role="img" aria-label="{txt_label}">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg1}"/>
      <stop offset="100%" stop-color="{bg2}"/>
    </linearGradient>
    <linearGradient id="bGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{rim_a}" stop-opacity="{stroke_op}"/>
      <stop offset="100%" stop-color="{rim_b}" stop-opacity="{stroke_op}"/>
    </linearGradient>
    <linearGradient id="topSheen" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{sheen}"/>
      <stop offset="100%" stop-color="rgba(255,255,255,0)"/>
    </linearGradient>
  </defs>
  <rect x="0.7" y="0.7" width="{w - 1.4:.1f}" height="24.6" rx="12.3" fill="url(#bg)" stroke="url(#bGrad)" stroke-width="1"/>
  <rect x="2" y="1.4" width="{w - 4}" height="10" rx="8" fill="url(#topSheen)"/>
  <g transform="translate(11.5, 13)" fill="none" stroke="{ico}" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round">
    <path d="M0 0 C2.1 -3.6, 5.1 -4.6, 6.5 -4.6 C7.9 -4.6, 10.9 -3.6, 13 0 C10.9 3.6, 7.9 4.6, 6.5 4.6 C5.1 4.6, 2.1 3.6, 0 0 Z"/>
    <circle cx="6.5" cy="0" r="1.9" fill="{ico}" stroke="none"/>
  </g>
  <text x="30.5" y="16.9" font-size="11.2" font-weight="600" fill="{txt}" font-family="Inter, Segoe UI, -apple-system, Helvetica, Arial, sans-serif">{txt_label}</text>
</svg>
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="Use sample stats (no API token needed)")
    args = parser.parse_args()

    token = os.getenv("GITHUB_TOKEN", "").strip()
    if args.demo or not token:
        if not args.demo and not token:
            print("No GITHUB_TOKEN found; falling back to demo stats.")
        contribs = 2032
        repos = 34
        spark = [26, 38, 30, 28, 35, 52, 46, 38, 44, 58, 49, 64]
        weeks_days = make_demo_weeks()
        views = 896
    else:
        contribs, repos, spark, weeks_days = fetch_github_stats(USERNAME, token)
        views = fetch_komarev_views(USERNAME, fallback=896)
        print(f"Fetched live stats for {USERNAME}: {contribs:,} contributions, {repos} public repos ({len(weeks_days)} weeks), {views:,} views")

    snow_on = should_snow()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    card_path = OUT_DIR / CARD_FILENAME
    card_path.write_text(render_card_svg(contribs, repos, spark, weeks_days, snow_on), encoding="utf-8")
    print(f"Wrote {card_path} ({card_path.stat().st_size // 1024} KB, snow={'ON' if snow_on else 'OFF'})")

    (OUT_DIR / "btn-views-dark.svg").write_text(render_views_pill(views, dark=True), encoding="utf-8")
    (OUT_DIR / "btn-views-light.svg").write_text(render_views_pill(views, dark=False), encoding="utf-8")
    print(f"Wrote matching views pills ({views:,} views)")


if __name__ == "__main__":
    main()
