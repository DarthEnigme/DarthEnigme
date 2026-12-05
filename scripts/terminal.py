"""Terminal theme: the retro terminal with gradients and a glassy shine."""
import datetime as dt
import math
from html import escape

from github_data import streaks, top_languages

MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
CHAR = 7.8  # approximate width of one 13px monospace character


GRADIENT = ["#3fb950", "#2dd4bf", "#58a6ff", "#a371f7"]
UNLIT = "#ffffff"  # drawn at low opacity


def stops(colors):
    n = len(colors) - 1
    return "".join(f'<stop offset="{i / n:.2f}" stop-color="{c}"/>' for i, c in enumerate(colors))


def frame(w, h, title, body, glows):
    glow_svg = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r, c in glows)
    lights = "".join(
        f'<circle cx="{x}" cy="15" r="6" fill="{c}"/>'
        f'<ellipse cx="{x}" cy="12.6" rx="3.6" ry="2.2" fill="#fff" opacity=".45"/>'
        for x, c in ((20, "#ff5f57"), (40, "#febc2e"), (60, "#28c840"))
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{MONO}" font-size="13">
<defs>
  <clipPath id="clip"><rect width="{w}" height="{h}" rx="12"/></clipPath>
  <filter id="blur" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="50"/></filter>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#0d1117"/><stop offset="1" stop-color="#121a2b"/>
  </linearGradient>
  <linearGradient id="sheen" x1="0" y1="0" x2="0.25" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".11"/>
    <stop offset=".35" stop-color="#fff" stop-opacity=".03"/>
    <stop offset="1" stop-color="#fff" stop-opacity="0"/>
  </linearGradient>
  <linearGradient id="bar" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".09"/>
    <stop offset="1" stop-color="#fff" stop-opacity=".03"/>
  </linearGradient>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".45"/>
    <stop offset=".45" stop-color="#fff" stop-opacity=".08"/>
    <stop offset="1" stop-color="#fff" stop-opacity=".25"/>
  </linearGradient>
  <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">{stops(GRADIENT)}</linearGradient>
</defs>
<style>
  .t{{fill:#e6edf3}} .m{{fill:#8b949e}} .g{{fill:#3fb950}}
  .cur{{animation:blink 1.1s steps(1) infinite}}
  @keyframes blink{{50%{{opacity:0}}}}
</style>
<g clip-path="url(#clip)">
  <rect width="{w}" height="{h}" fill="url(#bg)"/>
  <g filter="url(#blur)" opacity=".35">{glow_svg}</g>
  <rect width="{w}" height="30" fill="url(#bar)"/>
  <line x1="0" x2="{w}" y1="30.5" y2="30.5" stroke="#fff" stroke-opacity=".08"/>
  {lights}
  <text x="{w / 2}" y="20" class="m" font-size="12" text-anchor="middle">{escape(title)}</text>
  {body}
  <rect width="{w}" height="{h}" fill="url(#sheen)"/>
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="11.5" fill="none" stroke="url(#edge)"/>
</svg>
"""


def prompt(x, y, command, blink=False):
    cur = '<tspan fill="url(#accent)" class="cur">█</tspan>' if blink else ""
    return (f'<text x="{x}" y="{y}" xml:space="preserve"><tspan class="g">$</tspan> '
            f'<tspan class="t">{escape(command)}</tspan>{cur}</text>')


def leader_row(x, x_end, y, label, value, value_class="t"):
    """`label ........ value`, with the dots drawn as a dashed line."""
    start = x + len(label) * CHAR + 8
    stop = x_end - len(value) * CHAR - 8
    dots = (f'<line x1="{start:.0f}" x2="{stop:.0f}" y1="{y - 4}" y2="{y - 4}" '
            f'stroke="#fff" stroke-opacity=".14" stroke-width="2" stroke-dasharray="2 4"/>' if stop > start else "")
    return (f'<text x="{x}" y="{y}" class="m">{escape(label)}</text>{dots}'
            f'<text x="{x_end}" y="{y}" class="{value_class}" font-weight="700" '
            f'text-anchor="end">{escape(value)}</text>')


def contributions_card(user, counts, today):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    series = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    current, longest = streaks(counts, today)
    peak = max(series) or 1

    w, h = 900, 250
    x0, x1, base, levels = 292, 876, 206, 18
    col = (x1 - x0) / len(series)
    leds = []
    for i, v in enumerate(series):
        # square-root scale keeps quiet weeks visible next to a busy one
        lit = math.ceil((v / peak) ** 0.5 * levels) if v else 0
        x = x0 + i * col
        for r in range(levels):
            paint = 'fill="url(#led)"' if r < lit else f'fill="{UNLIT}" fill-opacity=".05"'
            leds.append(f'<rect x="{x:.1f}" y="{base - (r + 1) * 7 + 2}" width="{col - 3:.1f}" '
                        f'height="5" rx="1.5" {paint}/>')

    months, last_month, last_x = [], None, -99
    for i, wk in enumerate(weeks):
        m = wk["contributionDays"][0]["date"][:7]
        x = x0 + i * col
        if m != last_month and x - last_x > 34 and x < x1 - 20:
            name = dt.date.fromisoformat(m + "-01").strftime("%b").lower()
            months.append(f'<text x="{x:.1f}" y="{base + 22}" class="m" font-size="11">{name}</text>')
            last_x = x
        last_month = m

    rows = [("streak", f"{current}d"), ("longest", f"{longest}d"),
            ("all-time", f"{sum(counts.values()):,}")]
    side = "".join(leader_row(24, 256, 154 + i * 24, k, v) for i, (k, v) in enumerate(rows))
    body = f"""{prompt(24, 58, "git log --since=1.year --all | wc -l ", blink=True)}
  <linearGradient id="led" gradientUnits="userSpaceOnUse" x1="0" y1="{base}" x2="0" y2="{base - levels * 7}">{stops(GRADIENT)}</linearGradient>
  <text x="24" y="114"><tspan fill="url(#accent)" font-size="44" font-weight="800">{cal['totalContributions']:,}</tspan><tspan class="m" dx="10">contributions</tspan></text>
  {side}
  <text x="{x1}" y="58" class="m" font-size="11" text-anchor="end">peak {peak}/wk</text>
  {''.join(leds)}
  {''.join(months)}"""
    return frame(w, h, "darthenigme@github: ~/contributions", body,
                 [(150, 60, 140, "#3fb950"), (560, 250, 170, "#1f6feb"), (880, 40, 140, "#8957e5")])


def stats_card(user):
    repos = user["repositories"]
    cc = user["contributionsCollection"]
    rows = [
        ("commits (1y)", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
        ("stars", sum(r["stargazerCount"] for r in repos["nodes"])),
        ("pull requests", user["pullRequests"]["totalCount"]),
        ("issues", user["issues"]["totalCount"]),
        ("public repos", repos["totalCount"]),
        ("followers", user["followers"]["totalCount"]),
    ]
    lines = "".join(leader_row(24, 416, 86 + i * 22, k, f"{v:,}") for i, (k, v) in enumerate(rows))
    body = f'{prompt(24, 58, "gh stats")}{lines}{prompt(24, 222, "", blink=True)}'
    return frame(440, 240, "darthenigme@github: ~/stats", body,
                 [(40, 230, 120, "#1f6feb"), (420, 30, 120, "#3fb950")])


def languages_card(user):
    segments, seg_w = 20, 8
    rows = ""
    for i, (name, share) in enumerate(top_languages(user)):
        y = 86 + i * 22
        lit = max(1, round(share * segments))
        bar = "".join(
            f'<rect x="{150 + s * (seg_w + 2)}" y="{y - 10}" width="{seg_w}" height="11" rx="2" '
            + ('fill="url(#lang)"/>' if s < lit else f'fill="{UNLIT}" fill-opacity=".06"/>')
            for s in range(segments)
        )
        rows += (f'<text x="24" y="{y}" class="t">{escape(name)}</text>{bar}'
                 f'<text x="416" y="{y}" class="m" text-anchor="end">{share:5.1%}</text>')
    grad = (f'<linearGradient id="lang" gradientUnits="userSpaceOnUse" x1="150" y1="0" '
            f'x2="{150 + segments * (seg_w + 2)}" y2="0">{stops(GRADIENT)}</linearGradient>')
    body = f'{grad}{prompt(24, 58, "gh langs --top 6")}{rows}{prompt(24, 222, "", blink=True)}'
    return frame(440, 240, "darthenigme@github: ~/languages", body,
                 [(420, 230, 130, "#8957e5"), (30, 30, 110, "#3fb950")])
