#!/usr/bin/env python3
"""
Generates Seanix's ultra-clean, low-height Aurora Frost Glass profile SVG:
- Exact interlocking hexagonal SX brand logo
- Seanix @SeanixReal / Computer Engineering
- Live GitHub contribution boxes heatmap (real last 37 weeks, pastel pink -> lavender -> sky blue)
- Flowing CSS-animated snowflakes (auto-enabled in Dec & Jan)
- Matching compact pill buttons (Portfolio with web globe icon, LinkedIn, Email)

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
CARD_FILENAME = "aurora-frost-v5.svg"

# "auto" = snows in December & January | "on" = always | "off" = never
SNOW_MODE = os.getenv("SNOW_MODE", "auto").strip().lower()

W, H = 970, 186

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


def fetch_github_contributions(username: str, token: str):
    query = """
    query($login: String!) {
      user(login: $login) {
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

    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    total_contribs = cal["totalContributions"]
    weeks_days = [[d["contributionCount"] for d in w["contributionDays"]] for w in cal["weeks"]]
    return total_contribs, weeks_days


def make_demo_weeks():
    rng = random.Random(2026)
    weeks = []
    for _ in range(37):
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
    """Render last 37 weeks x 7 days as real GitHub-style pastel heatmap boxes."""
    num_weeks = 37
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

    # Centered inside right frosted tray x:496..888 (w=392), y:48..138 (h=90)
    start_x = 496 + (392 - grid_w) / 2.0
    start_y = 48 + (90 - grid_h) / 2.0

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
        10%  { opacity: 1; }
        88%  { opacity: 1; }
        100% { transform: translateY(226px); opacity: 0; }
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
    for i in range(14):
        if i < 10:
            x = rng.choice([rng.uniform(12, 52), rng.uniform(918, 958)])
            alpha = round(rng.uniform(0.60, 0.92), 2)
        else:
            x = rng.uniform(120, 860)
            alpha = round(rng.uniform(0.26, 0.45), 2)

        r = round(rng.uniform(4.2, 7.6), 1)
        dur = round(rng.uniform(5.2, 8.4), 2)
        delay = round(-rng.uniform(0.0, dur), 2)
        sway_dur = round(dur * 0.62, 2)
        arms = make_crystal_arms(r)
        elems.append(
            f'<g transform="translate({x:.1f}, -16)">'
            f'<g style="animation: fall {dur}s linear {delay}s infinite;">'
            f'<g style="animation: sway {sway_dur}s ease-in-out {delay}s infinite alternate;" opacity="{alpha}" stroke="#ffffff" stroke-width="{max(1.0, r*0.2):.2f}" stroke-linecap="round">'
            f'<g style="animation: spin {dur*1.7:.2f}s linear infinite;">{arms}</g>'
            f'</g></g></g>'
        )

    for _ in range(30):
        x = rng.uniform(8, W - 8)
        r = round(rng.uniform(1.3, 3.2), 1)
        alpha = round(rng.uniform(0.45, 0.88) if (x < 64 or x > 906) else rng.uniform(0.25, 0.46), 2)
        dur = round(rng.uniform(4.2, 7.8), 2)
        delay = round(-rng.uniform(0.0, dur), 2)
        sway_dur = round(dur * 0.65, 2)
        elems.append(
            f'<g transform="translate({x:.1f}, -10)">'
            f'<g style="animation: fall {dur}s linear {delay}s infinite;">'
            f'<circle cx="0" cy="0" r="{r}" fill="#ffffff" opacity="{alpha}" style="animation: sway {sway_dur}s ease-in-out {delay}s infinite alternate;"/>'
            f'</g></g>'
        )

    return css, "\n    ".join(elems)


def render_card_svg(total_contribs: int, weeks_days, snow_enabled: bool) -> str:
    contrib_boxes = build_contrib_boxes(weeks_days)
    snow_css, snow_elems = build_snowflakes_svg(snow_enabled)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Seanix — Computer Engineering ({total_contribs:,} contributions)">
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
    <radialGradient id="blobPink" cx="8%" cy="22%" r="42%">
      <stop offset="0%" stop-color="#ff9ece" stop-opacity="0.92"/>
      <stop offset="55%" stop-color="#fbcfe8" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#fbcfe8" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="blobSky" cx="92%" cy="25%" r="42%">
      <stop offset="0%" stop-color="#7dd3fc" stop-opacity="0.88"/>
      <stop offset="55%" stop-color="#bae6fd" stop-opacity="0.44"/>
      <stop offset="100%" stop-color="#bae6fd" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="blobBlueBL" cx="12%" cy="95%" r="34%">
      <stop offset="0%" stop-color="#93c5fd" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#93c5fd" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="blobLavBR" cx="88%" cy="92%" r="34%">
      <stop offset="0%" stop-color="#c4b5fd" stop-opacity="0.62"/>
      <stop offset="100%" stop-color="#c4b5fd" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="blobPearl" cx="50%" cy="25%" r="38%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.82"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0"/>
    </radialGradient>

    <!-- Frosted glass surfaces -->
    <linearGradient id="mainGlass" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.76"/>
      <stop offset="52%" stop-color="#ffffff" stop-opacity="0.60"/>
      <stop offset="100%" stop-color="#f8fbff" stop-opacity="0.68"/>
    </linearGradient>
    <linearGradient id="subGlass" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#ffffff" stop-opacity="0.50"/>
    </linearGradient>

    <!-- Personal brand pink -> lavender -> sky-blue gradient -->
    <linearGradient id="sxGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#f38dc3"/>
      <stop offset="50%" stop-color="#b4a0f2"/>
      <stop offset="100%" stop-color="#76c8f7"/>
    </linearGradient>

    <!-- Soft ambient glass shadows -->
    <filter id="cardShadow" x="-8%" y="-14%" width="116%" height="140%">
      <feDropShadow dx="0" dy="8" stdDeviation="12" flood-color="#8b9fd9" flood-opacity="0.18"/>
      <feDropShadow dx="0" dy="3" stdDeviation="5" flood-color="#f4a8d0" flood-opacity="0.12"/>
    </filter>
    <filter id="softShadow" x="-8%" y="-14%" width="116%" height="140%">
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

    <!-- Single Minimal Frosted Glass Card -->
    <g filter="url(#cardShadow)">
      <rect x="56" y="26" width="858" height="134" rx="22" fill="url(#mainGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.6"/>
    </g>
    <rect x="57.5" y="27.5" width="855" height="131" rx="20.5" fill="none" stroke="rgba(255,255,255,0.45)" stroke-width="0.9"/>

    <!-- Glossy Frosted Squircle with Exact Hexagonal Interlocking SX Logo -->
    <g filter="url(#softShadow)">
      <rect x="84" y="57" width="72" height="72" rx="19" fill="rgba(255,255,255,0.92)" stroke="rgba(255,255,255,1)" stroke-width="1.6"/>
    </g>
    <ellipse cx="140" cy="72" rx="6" ry="4" fill="#ffffff" opacity="0.88"/>
    <g transform="translate(72.5, 46.5) scale(1.36)" fill="none" stroke="url(#sxGrad)" stroke-width="3.6" stroke-linecap="butt" stroke-linejoin="miter" stroke-miterlimit="6">
      <path d="M35.2 29.0 L35.2 23.8 L26.2 18.2 L17.2 23.8 L17.2 30.2 L35.5 41.2 L35.5 46.2 L26.2 51.8 L17.2 46.2 L17.2 39.2"/>
      <path d="M35.2 29.0 L51.8 39.2 L51.8 50.8 L42.2 45.0"/>
      <path d="M42.6 25.0 L51.8 19.2 L51.8 30.2 L41.2 36.8"/>
    </g>

    <!-- Identity -->
    <text x="176" y="90" font-size="35" font-weight="800" fill="#0f172a" letter-spacing="-0.8">Seanix</text>
    <text x="291" y="89" font-size="18.5" font-weight="500" fill="#64748b">@SeanixReal</text>
    <text x="176" y="117" font-size="14.5" font-weight="500" fill="#475569">Computer Engineering</text>

    <!-- Right: Real Live Pastel GitHub Contribution Boxes (last 37 weeks) -->
    <g filter="url(#softShadow)">
      <rect x="496" y="48" width="392" height="90" rx="15" fill="url(#subGlass)" stroke="rgba(255,255,255,0.92)" stroke-width="1.2"/>
    </g>
    <g>
      {contrib_boxes}
    </g>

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
        total_contribs = 2028
        weeks_days = make_demo_weeks()
    else:
        total_contribs, weeks_days = fetch_github_contributions(USERNAME, token)
        print(f"Fetched live contributions for {USERNAME}: {total_contribs:,} across {len(weeks_days)} weeks")

    snow_on = should_snow()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    card_path = OUT_DIR / CARD_FILENAME
    card_path.write_text(render_card_svg(total_contribs, weeks_days, snow_on), encoding="utf-8")
    print(f"Wrote {card_path} ({card_path.stat().st_size // 1024} KB, snow={'ON' if snow_on else 'OFF'})")


if __name__ == "__main__":
    main()
