#!/usr/bin/env python3
"""
Generates Seanix's single seamless light pink & blue Aurora Frost Glass profile SVG
(zero slice seams forever!) with:
- Exact interlocking hexagonal SX brand logo
- Live GitHub contribution boxes heatmap (last 34 weeks, pink -> lavender -> sky blue)
- Live GitHub contribution count, public owned repo count, and 12-month sparkline
- Flowing CSS-animated snowflakes (auto-enabled in Dec & Jan)
- Matching frosted pill SVG buttons (Portfolio with web globe icon, LinkedIn, Email)

Zero third-party dependencies (pure Python 3 stdlib).
"""

import argparse
import datetime
import json
import math
import os
import random
import urllib.request
from pathlib import Path

USERNAME = os.getenv("GITHUB_USERNAME", "SeanixReal")
OUT_DIR = Path(os.getenv("OUTPUT_DIR", "assets"))
CARD_FILENAME = "aurora-frost-v4.svg"
PORTFOLIO_BTN_FILENAME = "btn-portfolio-v2.svg"

# "auto" = snows in December & January | "on" = always | "off" = never
SNOW_MODE = os.getenv("SNOW_MODE", "auto").strip().lower()

W, H = 970, 326

TECH_STACK = [
    ("TypeScript", "#3178c6"),
    ("React", "#38bdf8"),
    ("Next.js", "#0f172a"),
    ("Astro", "#9333ea"),
    ("C#", "#7c3aed"),
    ("C", "#64748b"),
    ("Python", "#2563eb"),
    ("SQL", "#f59e0b"),
]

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
    for wi in range(34):
        days = []
        for di in range(7):
            # Realistic student/builder pattern with active streaks
            wave = math.sin(wi * 0.45) * 0.35 + 0.55
            roll = rng.random()
            if roll < 0.16:
                days.append(0)
            elif roll < 0.42:
                days.append(rng.randint(1, 3))
            elif roll < 0.72:
                days.append(rng.randint(4, 8))
            elif roll < 0.90:
                days.append(rng.randint(9, 15 if wave > 0.5 else 11))
            else:
                days.append(rng.randint(16, 28))
        weeks.append(days)
    return weeks


def build_contrib_boxes(weeks_days) -> str:
    """Render last 34 weeks x 7 days as crisp GitHub-style pastel heatmap boxes."""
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

    # Centered inside frosted mini-panel x:506..876 (w=370), y:62..140 (h=78)
    start_x = 506 + (370 - grid_w) / 2.0
    start_y = 62 + (78 - grid_h) / 2.0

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
        100% { transform: translateY(366px); opacity: 0; }
      }
      @keyframes sway {
        0%   { transform: translateX(-9px); }
        100% { transform: translateX(9px); }
      }
      @keyframes spin {
        0%   { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
      }
    """

    elems = []
    for i in range(18):
        if i < 12:
            x = rng.choice([rng.uniform(14, 145), rng.uniform(825, 956)])
            alpha = round(rng.uniform(0.60, 0.92), 2)
        else:
            x = rng.uniform(180, 790)
            alpha = round(rng.uniform(0.28, 0.46), 2)

        r = round(rng.uniform(4.4, 8.2), 1)
        dur = round(rng.uniform(6.2, 9.6), 2)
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

    for _ in range(42):
        x = rng.uniform(10, W - 10)
        r = round(rng.uniform(1.4, 3.6), 1)
        alpha = round(rng.uniform(0.45, 0.88) if (x < 160 or x > 810) else rng.uniform(0.26, 0.48), 2)
        dur = round(rng.uniform(4.6, 9.0), 2)
        delay = round(-rng.uniform(0.0, dur), 2)
        sway_dur = round(dur * 0.65, 2)
        elems.append(
            f'<g transform="translate({x:.1f}, -10)">'
            f'<g style="animation: fall {dur}s linear {delay}s infinite;">'
            f'<circle cx="0" cy="0" r="{r}" fill="#ffffff" opacity="{alpha}" style="animation: sway {sway_dur}s ease-in-out {delay}s infinite alternate;"/>'
            f'</g></g>'
        )

    return css, "\n    ".join(elems)


def build_tech_chips():
    chips = []
    start_x, start_y = 116, 200
    row_gap, chip_h, chip_gap = 9, 30, 8

    def est_width(label: str) -> float:
        return max(50, len(label) * 6.9 + 34)

    cx, cy = start_x, start_y
    for idx, (label, color) in enumerate(TECH_STACK):
        if idx == 4:
            cx = start_x
            cy += chip_h + row_gap
        cw = est_width(label)
        chips.append(
            f'<g>'
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cw:.1f}" height="{chip_h}" rx="9.5" fill="rgba(255,255,255,0.88)" stroke="rgba(218,226,238,0.88)" stroke-width="1"/>'
            f'<circle cx="{cx + 13:.1f}" cy="{cy + chip_h/2:.1f}" r="4.2" fill="{color}"/>'
            f'<text x="{cx + 23:.1f}" y="{cy + 19.5:.1f}" font-size="12.5" font-weight="600" fill="#1e293b">{label}</text>'
            f'</g>'
        )
        cx += cw + chip_gap
    return "\n    ".join(chips)


def render_card_svg(contribs: int, repos: int, spark_points, weeks_days, snow_enabled: bool) -> str:
    line_path, area_path = smooth_sparkline_paths(spark_points, 718, 192, 126, 40)
    contrib_boxes = build_contrib_boxes(weeks_days)
    snow_css, snow_elems = build_snowflakes_svg(snow_enabled)
    tech_chips = build_tech_chips()
    contribs_str = f"{contribs:,}"
    repos_label = f"{repos} repo" if repos == 1 else f"{repos} repos"
    label_x = 532 + len(contribs_str) * 18.2 + (2 if "," in contribs_str else 10)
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
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.74"/>
      <stop offset="52%" stop-color="#ffffff" stop-opacity="0.58"/>
      <stop offset="100%" stop-color="#f8fbff" stop-opacity="0.66"/>
    </linearGradient>
    <linearGradient id="subGlass" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0.52"/>
    </linearGradient>

    <!-- Personal brand pink -> lavender -> sky-blue gradients -->
    <linearGradient id="sxGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f38dc3"/>
      <stop offset="50%" stop-color="#b4a0f2"/>
      <stop offset="100%" stop-color="#76c8f7"/>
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
    <linearGradient id="openPill" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#dbeafe"/>
      <stop offset="100%" stop-color="#fce7f3"/>
    </linearGradient>

    <!-- Soft ambient glass shadows -->
    <filter id="cardShadow" x="-8%" y="-10%" width="116%" height="130%">
      <feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#8b9fd9" flood-opacity="0.18"/>
      <feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#f4a8d0" flood-opacity="0.12"/>
    </filter>
    <filter id="softShadow" x="-8%" y="-12%" width="116%" height="136%">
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
      <rect x="70" y="34" width="830" height="258" rx="22" fill="url(#mainGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.6"/>
    </g>
    <rect x="71.5" y="35.5" width="827" height="255" rx="20.5" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="0.9"/>

    <!-- Glossy Frosted Squircle with Exact Hexagonal Interlocking SX Logo -->
    <g filter="url(#softShadow)">
      <rect x="100" y="64" width="72" height="72" rx="19" fill="rgba(255,255,255,0.92)" stroke="rgba(255,255,255,1)" stroke-width="1.6"/>
    </g>
    <ellipse cx="156" cy="79" rx="6" ry="4" fill="#ffffff" opacity="0.88"/>
    <g transform="translate(88.5, 53.5) scale(1.36)" fill="none" stroke="url(#sxGrad)" stroke-width="3.6" stroke-linecap="butt" stroke-linejoin="miter" stroke-miterlimit="6">
      <path d="M35.2 29.0 L35.2 23.8 L26.2 18.2 L17.2 23.8 L17.2 30.2 L35.5 41.2 L35.5 46.2 L26.2 51.8 L17.2 46.2 L17.2 39.2"/>
      <path d="M35.2 29.0 L51.8 39.2 L51.8 50.8 L42.2 45.0"/>
      <path d="M42.6 25.0 L51.8 19.2 L51.8 30.2 L41.2 36.8"/>
    </g>

    <!-- Name, Handle & Subtitle -->
    <text x="192" y="99" font-size="34" font-weight="800" fill="#0f172a" letter-spacing="-0.8">Seanix</text>
    <text x="304" y="98" font-size="18.5" font-weight="500" fill="#64748b">@SeanixReal</text>
    <text x="192" y="125" font-size="14.5" font-weight="500" fill="#475569">Computer Engineering</text>

    <!-- Top-Right: Live Pastel GitHub Contribution Boxes (last 34 weeks) -->
    <g filter="url(#softShadow)">
      <rect x="506" y="62" width="370" height="78" rx="14" fill="url(#subGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.2"/>
    </g>
    <g>
      {contrib_boxes}
    </g>

    <!-- Left Inner Panel: TECH STACK -->
    <g filter="url(#softShadow)">
      <rect x="100" y="162" width="388" height="114" rx="16" fill="url(#subGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.2"/>
    </g>
    <text x="118" y="185" font-size="11" font-weight="700" fill="#64748b" letter-spacing="0.9">TECH STACK</text>
    {tech_chips}

    <!-- Right Inner Panel: LIVE SNAPSHOT -->
    <g filter="url(#softShadow)">
      <rect x="506" y="162" width="370" height="114" rx="16" fill="url(#subGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.2"/>
    </g>
    <text x="524" y="185" font-size="11" font-weight="700" fill="#64748b" letter-spacing="0.9">SNAPSHOT</text>

    <!-- Dynamic Live Stats -->
    <text x="524" y="226" font-size="31" font-weight="800" fill="url(#statGrad)" letter-spacing="-0.8">{contribs_str}</text>
    <text x="{label_x:.1f}" y="213" font-size="12" font-weight="500" fill="#64748b">contributions</text>
    <text x="{label_x:.1f}" y="228" font-size="12" font-weight="600" fill="#475569">{repos_label}</text>

    <!-- Dynamic 12-month Sparkline Curve -->
    <path d="{area_path}" fill="url(#waveFill)"/>
    <path d="{line_path}" fill="none" stroke="url(#waveStroke)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>

    <!-- Bottom row: Interests + Status Pill -->
    <text x="524" y="258" font-size="12" font-weight="500" fill="#64748b">Chess · Running · Games</text>
    <rect x="720" y="240" width="136" height="24" rx="12" fill="url(#openPill)" stroke="rgba(255,255,255,0.92)" stroke-width="1"/>
    <text x="788" y="256" text-anchor="middle" font-size="11" font-weight="600" fill="#3b528c">Open to internships</text>

    <!-- Dynamic Flowing Snowflakes -->
    {snow_elems}
  </g>
</svg>
'''


def render_pill_svg(label: str, kind: str) -> str:
    if kind == "portfolio":
        w = 96
        c1, c2 = "#f5ebff", "#e0f2fe"
        border = "#d4d8f7"
        icon = (
            '<g fill="none" stroke="#7c3aed" stroke-width="1.45" stroke-linecap="round">'
            '<circle cx="17.5" cy="14" r="6.2"/>'
            '<ellipse cx="17.5" cy="14" rx="2.8" ry="6.2"/>'
            '<line x1="11.3" y1="14" x2="23.7" y2="14"/>'
            '</g>'
        )
        tx = 29.5
    elif kind == "linkedin":
        w = 92
        c1, c2 = "#e6f4ff", "#eef4ff"
        border = "#cce3f8"
        icon = (
            '<rect x="11.5" y="7.8" width="12.5" height="12.5" rx="2.6" fill="#0284c7"/>'
            '<text x="13.8" y="17.4" font-size="9" font-weight="800" fill="#ffffff" font-family="Inter, Segoe UI, Arial, sans-serif">in</text>'
        )
        tx = 29.5
    else:
        w = 74
        c1, c2 = "#fce7f3", "#f3e8ff"
        border = "#f3d1e4"
        icon = (
            '<rect x="11.5" y="9.2" width="12.5" height="9.4" rx="1.9" fill="none" stroke="#db2777" stroke-width="1.4"/>'
            '<path d="M12.2 10 L17.75 14.3 L23.3 10" fill="none" stroke="#db2777" stroke-width="1.35" stroke-linejoin="round"/>'
        )
        tx = 29.5

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 28" width="{w}" height="28" role="img" aria-label="{label}">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{c1}"/>
      <stop offset="100%" stop-color="{c2}"/>
    </linearGradient>
  </defs>
  <rect x="0.8" y="0.8" width="{w - 1.6:.1f}" height="26.4" rx="13.2" fill="url(#bg)" stroke="{border}" stroke-width="1"/>
  {icon}
  <text x="{tx}" y="18.2" font-size="12" font-weight="600" fill="#1e293b" font-family="Inter, Segoe UI, -apple-system, Helvetica, Arial, sans-serif">{label}</text>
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
        contribs = 2024
        repos = 34
        spark = [26, 38, 30, 28, 35, 52, 46, 38, 44, 58, 49, 64]
        weeks_days = make_demo_weeks()
    else:
        contribs, repos, spark, weeks_days = fetch_github_stats(USERNAME, token)
        print(f"Fetched live stats for {USERNAME}: {contribs:,} contributions, {repos} public repos")

    snow_on = should_snow()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    card_path = OUT_DIR / CARD_FILENAME
    card_path.write_text(render_card_svg(contribs, repos, spark, weeks_days, snow_on), encoding="utf-8")
    print(f"Wrote {card_path} ({card_path.stat().st_size // 1024} KB, snow={'ON' if snow_on else 'OFF'})")

    for fname, label, kind in [
        (PORTFOLIO_BTN_FILENAME, "Portfolio", "portfolio"),
        ("btn-linkedin-v2.svg", "LinkedIn", "linkedin"),
        ("btn-email-v2.svg", "Email", "email"),
    ]:
        p = OUT_DIR / fname
        p.write_text(render_pill_svg(label, kind), encoding="utf-8")
        print(f"Wrote {p}")


if __name__ == "__main__":
    main()
