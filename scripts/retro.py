"""Retro theme: a GitHub-dark terminal with LED meters and pixel bars."""
import datetime as dt
import math
from html import escape

from github_data import streaks, top_languages

MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
GREENS = ["#0e4429", "#006d32", "#26a641", "#39d353"]  # GitHub's contribution scale
OFF = "#161b22"
CHAR = 7.8  # approximate width of one 13px monospace character


def frame(w, h, title, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{MONO}" font-size="13">
<defs>
  <clipPath id="clip"><rect width="{w}" height="{h}" rx="6"/></clipPath>
  <pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000"/></pattern>
  <filter id="crt" x="-5%" y="-20%" width="110%" height="140%">
    <feGaussianBlur stdDeviation="1.2" result="b"/>
    <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>
<style>
  .t{{fill:#e6edf3}} .m{{fill:#7d8590}} .g{{fill:#39d353}} .b{{fill:#58a6ff}}
  .cur{{animation:blink 1.1s steps(1) infinite}}
  @keyframes blink{{50%{{opacity:0}}}}
</style>
<g clip-path="url(#clip)">
  <rect width="{w}" height="{h}" fill="#0d1117"/>
  <rect width="{w}" height="30" fill="#161b22"/>
  <line x1="0" x2="{w}" y1="30.5" y2="30.5" stroke="#30363d"/>
  <rect x="14" y="11" width="8" height="8" fill="#f85149"/>
  <rect x="28" y="11" width="8" height="8" fill="#d29922"/>
  <rect x="42" y="11" width="8" height="8" fill="#3fb950"/>
  <text x="{w / 2}" y="20" class="m" font-size="12" text-anchor="middle">{escape(title)}</text>
  <g filter="url(#crt)">{body}</g>
  <rect y="31" width="{w}" height="{h - 31}" fill="url(#scan)" opacity=".28"/>
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="5.5" fill="none" stroke="#30363d"/>
</svg>
"""


def prompt(x, y, command, blink=False):
    cur = '<tspan class="g cur">█</tspan>' if blink else ""
    return (f'<text x="{x}" y="{y}" xml:space="preserve"><tspan class="g">$</tspan> '
            f'<tspan class="t">{escape(command)}</tspan>{cur}</text>')


def leader_row(x, x_end, y, label, value, value_class="t"):
    """`label ........ value`, with the dots drawn as a dashed line."""
    start = x + len(label) * CHAR + 8
    stop = x_end - len(value) * CHAR - 8
    dots = (f'<line x1="{start:.0f}" x2="{stop:.0f}" y1="{y - 4}" y2="{y - 4}" '
            f'stroke="#30363d" stroke-width="2" stroke-dasharray="2 4"/>' if stop > start else "")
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
            colour = GREENS[min(r * 4 // levels, 3)] if r < lit else OFF
            leds.append(f'<rect x="{x:.1f}" y="{base - (r + 1) * 7 + 2}" width="{col - 3:.1f}" '
                        f'height="5" fill="{colour}"/>')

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
  <text x="24" y="114"><tspan class="g" font-size="44" font-weight="800">{cal['totalContributions']:,}</tspan><tspan class="m" dx="10">contributions</tspan></text>
  {side}
  <text x="{x1}" y="58" class="m" font-size="11" text-anchor="end">peak {peak}/wk</text>
  {''.join(leds)}
  {''.join(months)}"""
    return frame(w, h, "darthenigme@github: ~/contributions", body)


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
    return frame(440, 240, "darthenigme@github: ~/stats", body)


def languages_card(user):
    segments, seg_w = 20, 8
    rows = ""
    for i, (name, share) in enumerate(top_languages(user)):
        y = 86 + i * 22
        lit = max(1, round(share * segments))
        bar = "".join(
            f'<rect x="{150 + s * (seg_w + 2)}" y="{y - 10}" width="{seg_w}" height="11" '
            f'fill="{GREENS[3] if s < lit else OFF}"/>'
            for s in range(segments)
        )
        rows += (f'<text x="24" y="{y}" class="t">{escape(name)}</text>{bar}'
                 f'<text x="416" y="{y}" class="m" text-anchor="end">{share:5.1%}</text>')
    body = f'{prompt(24, 58, "gh langs --top 6")}{rows}{prompt(24, 222, "", blink=True)}'
    return frame(440, 240, "darthenigme@github: ~/languages", body)
