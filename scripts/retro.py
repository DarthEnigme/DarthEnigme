"""Retro theme: a terminal with glowing LED meters and pixel bars.

Colours come from a palette, so other themes (see daybreak.py) reuse the layout.
"""
import datetime as dt
import math
from html import escape

from github_data import streaks, top_languages

MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
CHAR = 7.8  # approximate width of one 13px monospace character

GITHUB = {
    "bg": "#0d1117",       # window background
    "bar": "#161b22",      # title bar
    "border": "#30363d",   # borders and dot leaders
    "text": "#e6edf3",
    "muted": "#7d8590",
    "accent": "#39d353",   # prompt, cursor, big number
    "ramp": ["#0e4429", "#006d32", "#26a641", "#39d353"],  # LEDs, dark to bright
    "off": "#161b22",      # unlit LEDs
    "lights": ["#f85149", "#d29922", "#3fb950"],  # window buttons
    "round_lights": False,  # round window buttons instead of square pixels
    "scanlines": True,      # CRT scanline overlay
}


def frame(w, h, title, body, p):
    if p.get("round_lights"):
        lights = "".join(f'<circle cx="{20 + i * 18}" cy="15" r="5.5" fill="{c}"/>'
                         for i, c in enumerate(p["lights"]))
    else:
        lights = "".join(f'<rect x="{14 + i * 14}" y="11" width="8" height="8" fill="{c}"/>'
                         for i, c in enumerate(p["lights"]))
    scan = (f'<rect y="31" width="{w}" height="{h - 31}" fill="url(#scan)" opacity=".28"/>'
            if p.get("scanlines", True) else "")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{MONO}" font-size="13">
<defs>
  <clipPath id="clip"><rect width="{w}" height="{h}" rx="6"/></clipPath>
  <pattern id="scan" width="4" height="3" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#000"/></pattern>
  <filter id="neon" x="-20%" y="-60%" width="140%" height="220%">
    <feGaussianBlur stdDeviation="3.5" result="halo"/>
    <feComponentTransfer in="halo" result="halo"><feFuncA type="linear" slope=".8"/></feComponentTransfer>
    <feMerge><feMergeNode in="halo"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
</defs>
<style>
  .t{{fill:{p['text']}}} .m{{fill:{p['muted']}}} .g{{fill:{p['accent']}}}
  .cur{{animation:blink 1.1s steps(1) infinite}}
  @keyframes blink{{50%{{opacity:0}}}}
</style>
<g clip-path="url(#clip)">
  <rect width="{w}" height="{h}" fill="{p['bg']}"/>
  <rect width="{w}" height="30" fill="{p['bar']}"/>
  <line x1="0" x2="{w}" y1="30.5" y2="30.5" stroke="{p['border']}"/>
  <g filter="url(#neon)">{lights}</g>
  <text x="{w / 2}" y="20" class="m" font-size="12" text-anchor="middle">{escape(title)}</text>
  {body}
  {scan}
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="5.5" fill="none" stroke="{p['border']}"/>
</svg>
"""


def glow(svg):
    return f'<g filter="url(#neon)">{svg}</g>'


def glow_text(markup):
    """Glow only the accent parts of a line of text.

    Filters can't target one <tspan>, so a copy with everything but the accent
    hidden is blurred underneath, and the sharp text is drawn on top.
    """
    halo = markup.replace('class="t"', 'class="t" fill-opacity="0"').replace(
        'class="m"', 'class="m" fill-opacity="0"')
    return glow(halo) + markup


def prompt(x, y, command, blink=False):
    cur = '<tspan class="g cur">█</tspan>' if blink else ""
    return glow_text(f'<text x="{x}" y="{y}" xml:space="preserve"><tspan class="g">$</tspan> '
                     f'<tspan class="t">{escape(command)}</tspan>{cur}</text>')


def leader_row(x, x_end, y, label, value, p):
    """`label ........ value`, with the dots drawn as a dashed line."""
    start = x + len(label) * CHAR + 8
    stop = x_end - len(value) * CHAR - 8
    dots = (f'<line x1="{start:.0f}" x2="{stop:.0f}" y1="{y - 4}" y2="{y - 4}" '
            f'stroke="{p["border"]}" stroke-width="2" stroke-dasharray="2 4"/>' if stop > start else "")
    return (f'<text x="{x}" y="{y}" class="m">{escape(label)}</text>{dots}'
            f'<text x="{x_end}" y="{y}" class="t" font-weight="700" '
            f'text-anchor="end">{escape(value)}</text>')


def ramp_colour(p, i, n, skip=0):
    """Colour i of n along the palette's ramp, leaving out its `skip` darkest colours."""
    ramp = p["ramp"][skip:]
    return ramp[min(i * len(ramp) // n, len(ramp) - 1)]


def contributions_card(user, counts, today, p=GITHUB):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    series = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    current, longest = streaks(counts, today)
    peak = max(series) or 1

    w, h = 900, 250
    x0, x1, base, levels = 292, 876, 206, 18
    col = (x1 - x0) / len(series)
    lit_leds, off_leds = [], []
    for i, v in enumerate(series):
        # square-root scale keeps quiet weeks visible next to a busy one
        lit = math.ceil((v / peak) ** 0.5 * levels) if v else 0
        x = x0 + i * col
        for r in range(levels):
            rect = (f'<rect x="{x:.1f}" y="{base - (r + 1) * 7 + 2}" width="{col - 3:.1f}" height="5" '
                    f'fill="{ramp_colour(p, r, levels) if r < lit else p["off"]}"/>')
            (lit_leds if r < lit else off_leds).append(rect)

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
    side = "".join(leader_row(24, 256, 154 + i * 24, k, v, p) for i, (k, v) in enumerate(rows))
    total = f"{cal['totalContributions']:,}"
    body = f"""{prompt(24, 58, "git log --since=1.year --all | wc -l ", blink=True)}
  {glow_text(f'<text x="24" y="114"><tspan class="g" font-size="44" font-weight="800">{total}</tspan><tspan class="m" dx="10">contributions</tspan></text>')}
  {side}
  <text x="{x1}" y="58" class="m" font-size="11" text-anchor="end">peak {peak}/wk</text>
  {''.join(off_leds)}{glow(''.join(lit_leds))}
  {''.join(months)}"""
    return frame(w, h, "darthenigme@github: ~/contributions", body, p)


def stats_card(user, p=GITHUB):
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
    lines = "".join(leader_row(24, 416, 86 + i * 22, k, f"{v:,}", p) for i, (k, v) in enumerate(rows))
    body = f'{prompt(24, 58, "gh stats")}{lines}{prompt(24, 222, "", blink=True)}'
    return frame(440, 240, "darthenigme@github: ~/stats", body, p)


def languages_card(user, p=GITHUB):
    segments, seg_w = 20, 8
    rows = ""
    for i, (name, share) in enumerate(top_languages(user)):
        y = 86 + i * 22
        lit = max(1, round(share * segments))
        on = off = ""
        for s in range(segments):
            x = 150 + s * (seg_w + 2)
            if s < lit:
                on += f'<rect x="{x}" y="{y - 10}" width="{seg_w}" height="11" fill="{ramp_colour(p, s, segments, skip=1)}"/>'
            else:
                off += f'<rect x="{x}" y="{y - 10}" width="{seg_w}" height="11" fill="{p["off"]}"/>'
        rows += (f'<text x="24" y="{y}" class="t">{escape(name)}</text>{off}{glow(on)}'
                 f'<text x="416" y="{y}" class="m" text-anchor="end">{share:5.1%}</text>')
    body = f'{prompt(24, 58, "gh langs --top 6")}{rows}{prompt(24, 222, "", blink=True)}'
    return frame(440, 240, "darthenigme@github: ~/languages", body, p)
