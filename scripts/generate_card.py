#!/usr/bin/env python3
"""
Generates Seanix's compact light pink & blue Aurora Frost Glass profile SVG
sliced into seamless clickable regions so Portfolio, LinkedIn, and Email work
directly ON the image inside GitHub README.md!

Also supports live GitHub contribution stats, repo count, real 12-month
sparkline curve, and auto-winter flowing CSS-animated snowflakes.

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

# "auto" = snows in December & January | "on" = always | "off" = never
SNOW_MODE = os.getenv("SNOW_MODE", "auto").strip().lower()

W, H = 970, 336

# Horizontal split between top hero row (with clickable pills) and bottom panels
SPLIT_Y = 148
# Vertical splits across top row matching Portfolio / LinkedIn / Email pill bounds
# Full card is 970px wide:
#   top-left:      0..606   (606px -> 62.47%)
#   btn-portfolio: 606..706 (100px -> 10.31%)  -> https://seanixreal.github.io/
#   btn-linkedin:  706..802 ( 96px ->  9.90%)  -> https://www.linkedin.com/in/seandelier/
#   btn-email:     802..970 (168px -> 17.32%)  -> mailto:seanix.apply@gmail.com
TOP_SLICES = [
    ("aurora-top-left.svg", 0, 606, "Seanix — Computer Engineering"),
    ("aurora-btn-portfolio.svg", 606, 706, "Portfolio"),
    ("aurora-btn-linkedin.svg", 706, 802, "LinkedIn"),
    ("aurora-btn-email.svg", 802, 970, "Email"),
]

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

    weekly = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
    buckets = 12
    points = []
    if len(weekly) >= buckets:
        step = len(weekly) / buckets
        for i in range(buckets):
            chunk = weekly[int(i * step) : max(int(i * step) + 1, int((i + 1) * step))]
            points.append(sum(chunk) / len(chunk))
    else:
        points = weekly or [1, 2, 1, 3, 2, 4]

    return total_contribs, total_repos, points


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


def build_region_snow(x_min, x_max, y_min, y_max, n_crystals, n_dots, seed):
    """Build flowing CSS-animated snowflakes strictly within a slice's safe x-bounds."""
    rng = random.Random(seed)
    span_y = (y_max - y_min) + 34
    elems = []
    for _ in range(n_crystals):
        x = rng.uniform(x_min + 10, x_max - 10)
        r = round(rng.uniform(4.2, 7.6), 1)
        alpha = round(rng.uniform(0.45, 0.85), 2)
        dur = round(rng.uniform(5.2, 8.6), 2)
        delay = round(-rng.uniform(0.0, dur), 2)
        sway_dur = round(dur * 0.62, 2)
        arms = make_crystal_arms(r)
        elems.append(
            f'<g transform="translate({x:.1f}, {y_min - 16:.1f})">'
            f'<g style="animation: fall_{seed} {dur}s linear {delay}s infinite;">'
            f'<g style="animation: sway {sway_dur}s ease-in-out {delay}s infinite alternate;" opacity="{alpha}" stroke="#ffffff" stroke-width="{max(1.0, r*0.2):.2f}" stroke-linecap="round">'
            f'<g style="animation: spin {dur*1.7:.2f}s linear infinite;">{arms}</g>'
            f'</g></g></g>'
        )
    for _ in range(n_dots):
        x = rng.uniform(x_min + 6, x_max - 6)
        r = round(rng.uniform(1.4, 3.3), 1)
        alpha = round(rng.uniform(0.35, 0.85), 2)
        dur = round(rng.uniform(4.4, 8.4), 2)
        delay = round(-rng.uniform(0.0, dur), 2)
        sway_dur = round(dur * 0.65, 2)
        elems.append(
            f'<g transform="translate({x:.1f}, {y_min - 10:.1f})">'
            f'<g style="animation: fall_{seed} {dur}s linear {delay}s infinite;">'
            f'<circle cx="0" cy="0" r="{r}" fill="#ffffff" opacity="{alpha}" style="animation: sway {sway_dur}s ease-in-out {delay}s infinite alternate;"/>'
            f'</g></g>'
        )
    css = f"""
      @keyframes fall_{seed} {{
        0%   {{ transform: translateY(0px); opacity: 0; }}
        10%  {{ opacity: 1; }}
        88%  {{ opacity: 1; }}
        100% {{ transform: translateY({span_y:.0f}px); opacity: 0; }}
      }}
    """
    return css, "\n    ".join(elems)


def build_tech_chips():
    chips = []
    start_x, start_y = 116, 206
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


def render_slice_svg(contribs: int, repos: int, spark_points, vx, vy, vw, vh, snow_enabled: bool, label: str) -> str:
    line_path, area_path = smooth_sparkline_paths(spark_points, 718, 198, 126, 40)
    tech_chips = build_tech_chips()
    contribs_str = f"{contribs:,}"
    repos_label = f"{repos} repo" if repos == 1 else f"{repos} repos"
    label_x = 532 + len(contribs_str) * 18.2 + (2 if "," in contribs_str else 10)
    if contribs < 1000:
        label_x -= 4

    snow_css = ""
    snow_elems = ""
    if snow_enabled:
        base_css = """
      @keyframes sway {
        0%   { transform: translateX(-7px); }
        100% { transform: translateX(7px); }
      }
      @keyframes spin {
        0%   { transform: rotate(0deg); }
        100% { transform: rotate(360deg); }
      }
        """
        # Tailored snow inside this slice (avoids harsh mid-flake cuts on button seams!)
        if vy == 0 and vw >= 500:  # top-left hero slice
            c1, e1 = build_region_snow(10, 145, 0, SPLIT_Y, 4, 10, 101)
            c2, e2 = build_region_snow(175, 585, 0, SPLIT_Y, 2, 7, 102)
            snow_css = base_css + c1 + c2
            snow_elems = e1 + "\n    " + e2
        elif vy == 0 and vx >= 800:  # top-right email slice (snow along right aurora edge)
            c1, e1 = build_region_snow(895, 960, 0, SPLIT_Y, 3, 9, 103)
            snow_css = base_css + c1
            snow_elems = e1
        elif vy == 0:  # portfolio/linkedin button slices (keep crisp & clean, subtle tiny dots only)
            c1, e1 = build_region_snow(vx + 6, vx + vw - 6, 0, SPLIT_Y, 0, 2, 200 + vx)
            snow_css = base_css + c1
            snow_elems = e1
        elif vy > 0:  # full-width bottom slice
            c1, e1 = build_region_snow(10, 145, SPLIT_Y, H, 5, 11, 301)
            c2, e2 = build_region_snow(825, 960, SPLIT_Y, H, 5, 11, 302)
            c3, e3 = build_region_snow(175, 795, SPLIT_Y, H, 2, 8, 303)
            snow_css = base_css + c1 + c2 + c3
            snow_elems = e1 + "\n    " + e2 + "\n    " + e3

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx} {vy} {vw} {vh}" width="{vw}" height="{vh}" preserveAspectRatio="xMidYMid slice" role="img" aria-label="{label}">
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

    <!-- Personal brand pink -> violet -> sky-blue gradients -->
    <linearGradient id="sxGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f58ac6"/>
      <stop offset="50%" stop-color="#b29ef5"/>
      <stop offset="100%" stop-color="#70c8fa"/>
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
    <linearGradient id="btnPort" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#fff1f7"/>
      <stop offset="100%" stop-color="#e8f3ff"/>
    </linearGradient>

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
      <rect x="70" y="38" width="830" height="260" rx="22" fill="url(#mainGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.6"/>
    </g>
    <rect x="71.5" y="39.5" width="827" height="257" rx="20.5" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="0.9"/>

    <!-- SX Brand Monogram Squircle (user's hexagonal interlocking SX logo) -->
    <g filter="url(#softShadow)">
      <rect x="100" y="68" width="70" height="70" rx="18" fill="rgba(255,255,255,0.92)" stroke="rgba(255,255,255,1)" stroke-width="1.5"/>
    </g>
    <g transform="translate(88, 60) scale(0.94)" fill="none" stroke="url(#sxGrad)" stroke-width="5.6" stroke-linecap="butt" stroke-linejoin="miter" stroke-miterlimit="6">
      <!-- Left hexagonal S ribbon -->
      <path d="M48.5 28 L38.5 21.5 L25.5 29.5 L25.5 39.5 L52.5 55.5 L52.5 62.5 L38.5 70.5 L25.5 62.5 L25.5 52.5"/>
      <!-- Right interlocking X diagonal & lower wing -->
      <path d="M50.5 31.5 L50.5 39.5 L74.5 54 L74.5 69 L60.5 60.5"/>
      <!-- Right upper X chevron arm -->
      <path d="M60.5 32 L74.5 23 L74.5 39 L61.5 46.5"/>
    </g>

    <!-- Name, Handle & Subtitle -->
    <text x="190" y="101" font-size="33" font-weight="800" fill="#0f172a" letter-spacing="-0.8">Seanix</text>
    <text x="299" y="100" font-size="18.5" font-weight="500" fill="#64748b">@SeanixReal</text>
    <text x="190" y="127" font-size="14.5" font-weight="500" fill="#475569">Computer Engineering</text>

    <!-- Top-right CLICKABLE link pills (each inside its own seamless slice!) -->
    <g filter="url(#softShadow)">
      <!-- Portfolio (x: 612..702 inside slice 606..706) -->
      <rect x="612" y="83" width="90" height="32" rx="16" fill="url(#btnPort)" stroke="rgba(255,255,255,0.95)" stroke-width="1.2"/>
      <rect x="625" y="94" width="13" height="10" rx="2.2" fill="none" stroke="#8b5cf6" stroke-width="1.5"/>
      <path d="M628.5 94 V92.5 C628.5 91.5 629.5 90.8 631.5 90.8 C633.5 90.8 634.5 91.5 634.5 92.5 V94" fill="none" stroke="#8b5cf6" stroke-width="1.4"/>
      <text x="644" y="103.5" font-size="12.5" font-weight="600" fill="#1e293b">Portfolio</text>

      <!-- LinkedIn (x: 710..798 inside slice 706..802) -->
      <rect x="710" y="83" width="88" height="32" rx="16" fill="rgba(240,249,255,0.92)" stroke="rgba(255,255,255,0.95)" stroke-width="1.2"/>
      <rect x="723" y="92.5" width="13" height="13" rx="2.6" fill="#0284c7"/>
      <text x="725.4" y="102.6" font-size="9.5" font-weight="800" fill="#ffffff">in</text>
      <text x="742" y="103.5" font-size="12.5" font-weight="600" fill="#1e293b">LinkedIn</text>

      <!-- Email (x: 806..876 inside slice 802..970) -->
      <rect x="806" y="83" width="70" height="32" rx="16" fill="rgba(253,242,248,0.92)" stroke="rgba(255,255,255,0.95)" stroke-width="1.2"/>
      <rect x="819" y="94" width="13" height="10" rx="2" fill="none" stroke="#db2777" stroke-width="1.5"/>
      <path d="M819.8 95 L825.5 99.6 L831.2 95" fill="none" stroke="#db2777" stroke-width="1.4" stroke-linejoin="round"/>
      <text x="838" y="103.5" font-size="12.5" font-weight="600" fill="#1e293b">Email</text>
    </g>

    <!-- Left Inner Panel: TECH STACK -->
    <g filter="url(#softShadow)">
      <rect x="100" y="168" width="388" height="114" rx="16" fill="url(#subGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.2"/>
    </g>
    <text x="118" y="191" font-size="11" font-weight="700" fill="#64748b" letter-spacing="0.9">TECH STACK</text>
    {tech_chips}

    <!-- Right Inner Panel: LIVE SNAPSHOT -->
    <g filter="url(#softShadow)">
      <rect x="506" y="168" width="370" height="114" rx="16" fill="url(#subGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.2"/>
    </g>
    <text x="524" y="191" font-size="11" font-weight="700" fill="#64748b" letter-spacing="0.9">SNAPSHOT</text>

    <text x="524" y="232" font-size="31" font-weight="800" fill="url(#statGrad)" letter-spacing="-0.8">{contribs_str}</text>
    <text x="{label_x:.1f}" y="219" font-size="12" font-weight="500" fill="#64748b">contributions</text>
    <text x="{label_x:.1f}" y="234" font-size="12" font-weight="600" fill="#475569">{repos_label}</text>

    <path d="{area_path}" fill="url(#waveFill)"/>
    <path d="{line_path}" fill="none" stroke="url(#waveStroke)" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>

    <text x="524" y="264" font-size="12" font-weight="500" fill="#64748b">Chess · Running · Games</text>
    <rect x="720" y="246" width="136" height="24" rx="12" fill="url(#openPill)" stroke="rgba(255,255,255,0.92)" stroke-width="1"/>
    <text x="788" y="262" text-anchor="middle" font-size="11" font-weight="600" fill="#3b528c">Open to internships</text>

    <!-- Dynamic Flowing Snowflakes -->
    {snow_elems}
  </g>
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
        contribs = 2022
        repos = 34
        spark = [26, 38, 30, 28, 35, 52, 46, 38, 44, 58, 49, 64]
    else:
        contribs, repos, spark = fetch_github_stats(USERNAME, token)
        print(f"Fetched live stats for {USERNAME}: {contribs:,} contributions, {repos} public repos")

    snow_on = should_snow()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Top row clickable slices
    for fname, x0, x1, label in TOP_SLICES:
        svg = render_slice_svg(contribs, repos, spark, x0, 0, x1 - x0, SPLIT_Y, snow_on, label)
        out = OUT_DIR / fname
        out.write_text(svg, encoding="utf-8")
        print(f"Wrote {out} ({out.stat().st_size // 1024} KB)")

    # Bottom full-width slice
    bottom_svg = render_slice_svg(contribs, repos, spark, 0, SPLIT_Y, W, H - SPLIT_Y, snow_on, "Tech stack and GitHub stats")
    bottom_out = OUT_DIR / "aurora-bottom.svg"
    bottom_out.write_text(bottom_svg, encoding="utf-8")
    print(f"Wrote {bottom_out} ({bottom_out.stat().st_size // 1024} KB, snow={'ON' if snow_on else 'OFF'})")


if __name__ == "__main__":
    main()
