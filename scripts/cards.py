#!/usr/bin/env python3
"""Render glass-style GitHub stats cards as SVG files.

Usage: GITHUB_TOKEN=... python scripts/cards.py [out_dir]
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from html import escape

LOGIN = os.environ.get("GH_LOGIN", "DarthEnigme")
TOKEN = os.environ["GITHUB_TOKEN"]
OUT = sys.argv[1] if len(sys.argv) > 1 else "cards"

FONT = "'Segoe UI',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Arial,sans-serif"
PALETTE = ["#38bdf8", "#a78bfa", "#f472b6", "#34d399", "#fbbf24", "#fb7185"]


def gql(query, **variables):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {TOKEN}", "User-Agent": "profile-cards"},
    )
    with urllib.request.urlopen(req) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]


MAIN = """query($login:String!){user(login:$login){
  createdAt followers{totalCount} pullRequests{totalCount} issues{totalCount}
  repositories(ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC,first:100){
    totalCount nodes{stargazerCount
      languages(first:10,orderBy:{field:SIZE,direction:DESC}){edges{size node{name}}}}}
  contributionsCollection{totalCommitContributions restrictedContributionsCount
    contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""

YEAR = """query($login:String!,$from:DateTime!,$to:DateTime!){user(login:$login){
  contributionsCollection(from:$from,to:$to){
    contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"""


def days_of(calendar):
    return [d for w in calendar["weeks"] for d in w["contributionDays"]]


def fetch():
    user = gql(MAIN, login=LOGIN)
    now = dt.datetime.now(dt.timezone.utc)
    counts = {}
    for year in range(int(user["createdAt"][:4]), now.year + 1):
        end = min(dt.datetime(year, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc), now)
        cal = gql(YEAR, login=LOGIN, **{"from": f"{year}-01-01T00:00:00Z", "to": end.isoformat()})
        for d in days_of(cal["contributionsCollection"]["contributionCalendar"]):
            counts[d["date"]] = d["contributionCount"]
    return user, counts, now.date()


def streaks(counts, today):
    longest = run = 0
    for _, c in sorted(counts.items()):
        run = run + 1 if c else 0
        longest = max(longest, run)
    day = today if counts.get(today.isoformat(), 0) else today - dt.timedelta(days=1)
    current = 0
    while counts.get(day.isoformat(), 0):
        current += 1
        day -= dt.timedelta(days=1)
    return current, longest


# ---------- SVG helpers ----------

def frame(w, h, blobs, body):
    blob_svg = "".join(
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}" opacity="{o}"/>' for x, y, r, c, o in blobs
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">
<defs>
  <clipPath id="clip"><rect width="{w}" height="{h}" rx="22"/></clipPath>
  <filter id="blur" x="-60%" y="-60%" width="220%" height="220%"><feGaussianBlur stdDeviation="46"/></filter>
  <filter id="glow" x="-10%" y="-40%" width="120%" height="180%">
    <feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
  </filter>
  <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#0a0f1f"/><stop offset="1" stop-color="#15112e"/>
  </linearGradient>
  <linearGradient id="sheen" x1="0" y1="0" x2="0.3" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".16"/>
    <stop offset=".4" stop-color="#fff" stop-opacity=".04"/>
    <stop offset="1" stop-color="#fff" stop-opacity=".02"/>
  </linearGradient>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".55"/>
    <stop offset=".45" stop-color="#fff" stop-opacity=".07"/>
    <stop offset="1" stop-color="#fff" stop-opacity=".3"/>
  </linearGradient>
  <linearGradient id="accent" x1="0" y1="0" x2="1" y2="0">
    <stop offset="0" stop-color="#38bdf8"/><stop offset=".55" stop-color="#a78bfa"/><stop offset="1" stop-color="#f472b6"/>
  </linearGradient>
  <linearGradient id="chip" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#fff" stop-opacity=".09"/><stop offset="1" stop-color="#fff" stop-opacity=".03"/>
  </linearGradient>
</defs>
<style>
  .lbl{{font-size:11px;font-weight:600;letter-spacing:1.8px;fill:#a3acd0}}
  .m{{font-size:12px;fill:#a3acd0}}
  .v{{font-weight:700;fill:#f1f3ff}}
  .draw{{stroke-dasharray:1;animation:draw 2s ease-out}}
  @keyframes draw{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}
</style>
<g clip-path="url(#clip)">
  <rect width="{w}" height="{h}" fill="url(#bg)"/>
  <g filter="url(#blur)" opacity=".7">{blob_svg}</g>
  <rect width="{w}" height="{h}" fill="url(#sheen)"/>
</g>
<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="21.5" fill="none" stroke="url(#edge)"/>
{body}
</svg>
"""


def chip(x, y, w, h):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="url(#chip)" '
            f'stroke="#fff" stroke-opacity=".12"/>')


def smooth(pts, floor):
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}"
    for i in range(len(pts) - 1):
        p0, p1, p2 = pts[max(i - 1, 0)], pts[i], pts[i + 1]
        p3 = pts[min(i + 2, len(pts) - 1)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, min(p1[1] + (p2[1] - p0[1]) / 6, floor))
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, min(p2[1] - (p3[1] - p1[1]) / 6, floor))
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


# ---------- cards ----------

def contributions_card(user, counts, today):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    series = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    current, longest = streaks(counts, today)
    alltime = sum(counts.values())

    w, h = 900, 270
    x0, x1, top, base = 280, 870, 52, 214
    peak = max(series) or 1
    step = (x1 - x0) / max(len(series) - 1, 1)
    # square-root scale keeps quiet weeks visible next to a busy one
    pts = [(x0 + i * step, base - (v / peak) ** 0.5 * (base - top)) for i, v in enumerate(series)]
    line = smooth(pts, base)
    area = f"{line} L{x1},{base} L{x0},{base} Z"

    grid = "".join(
        f'<line x1="{x0}" x2="{x1}" y1="{base - f * (base - top):.1f}" y2="{base - f * (base - top):.1f}" '
        f'stroke="#fff" stroke-opacity=".07" stroke-dasharray="3 5"/>'
        for f in (0.0, 0.5, 1.0)
    )
    months, last_month, last_x = [], None, -99
    for i, wk in enumerate(weeks):
        m = wk["contributionDays"][0]["date"][:7]
        x = x0 + i * step
        if m != last_month and x - last_x > 34 and x < x1 - 10:
            name = dt.date.fromisoformat(m + "-01").strftime("%b")
            months.append(f'<text x="{x:.1f}" y="{base + 22}" class="m" font-size="11">{name}</text>')
            last_x = x
        last_month = m
    lx, ly = pts[-1]

    rows = [("Current streak", f"{current} d"), ("Longest streak", f"{longest} d"),
            ("All-time", f"{alltime:,}")]
    side = "".join(
        f'{chip(28, 132 + i * 42, 220, 34)}'
        f'<text x="42" y="{153 + i * 42}" class="m">{label}</text>'
        f'<text x="234" y="{153 + i * 42}" class="v" font-size="15" text-anchor="end">{val}</text>'
        for i, (label, val) in enumerate(rows)
    )
    body = f"""<g>
  <text x="30" y="44" class="lbl">CONTRIBUTIONS · LAST YEAR</text>
  <text x="28" y="104" font-size="50" font-weight="800" fill="url(#accent)">{cal['totalContributions']:,}</text>
  {side}
  <text x="{x1}" y="44" class="m" text-anchor="end">peak {peak} / week</text>
  {grid}
  <linearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
    <stop offset="0" stop-color="#a78bfa" stop-opacity=".45"/>
    <stop offset="1" stop-color="#38bdf8" stop-opacity="0"/>
  </linearGradient>
  <path d="{area}" fill="url(#fill)"/>
  <path d="{line}" fill="none" stroke="url(#accent)" stroke-width="2.6" stroke-linecap="round"
        filter="url(#glow)" pathLength="1" class="draw"/>
  <circle cx="{lx:.1f}" cy="{ly:.1f}" r="9" fill="#f472b6" opacity=".25"/>
  <circle cx="{lx:.1f}" cy="{ly:.1f}" r="4" fill="#fff"/>
  {''.join(months)}
</g>"""
    blobs = [(120, 40, 130, "#7c3aed", .55), (520, 260, 150, "#0ea5e9", .4),
             (860, 30, 120, "#db2777", .4)]
    return frame(w, h, blobs, body)


def stats_card(user):
    repos = user["repositories"]
    cc = user["contributionsCollection"]
    items = [
        ("Commits · last year", cc["totalCommitContributions"] + cc["restrictedContributionsCount"]),
        ("Stars earned", sum(r["stargazerCount"] for r in repos["nodes"])),
        ("Pull requests", user["pullRequests"]["totalCount"]),
        ("Issues", user["issues"]["totalCount"]),
        ("Public repos", repos["totalCount"]),
        ("Followers", user["followers"]["totalCount"]),
    ]
    w, h = 440, 240
    tiles = ""
    for i, (label, val) in enumerate(items):
        x = 24 + (i % 2) * 202
        y = 60 + (i // 2) * 58
        tiles += (f'{chip(x, y, 190, 50)}'
                  f'<circle cx="{x + 16}" cy="{y + 18}" r="4" fill="{PALETTE[i]}"/>'
                  f'<text x="{x + 28}" y="{y + 22}" class="m" font-size="11">{label}</text>'
                  f'<text x="{x + 14}" y="{y + 42}" class="v" font-size="17">{val:,}</text>')
    body = f'<g><text x="26" y="40" class="lbl">GITHUB STATS</text>{tiles}</g>'
    blobs = [(40, 220, 120, "#0ea5e9", .45), (420, 20, 120, "#7c3aed", .5)]
    return frame(w, h, blobs, body)


def languages_card(user):
    sizes = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    top = sorted(sizes.items(), key=lambda kv: -kv[1])[:6]

    w, h = 440, 240
    bx, bw, by = 26, 388, 62
    bar, x = "", bx
    for i, (_, size) in enumerate(top):
        seg = bw * size / total
        bar += f'<rect x="{x:.1f}" y="{by}" width="{max(seg - 2, 1):.1f}" height="12" fill="{PALETTE[i]}"/>'
        x += seg
    legend = ""
    for i, (name, size) in enumerate(top):
        lx = 26 + (i % 2) * 202
        ly = 104 + (i // 2) * 40
        legend += (f'{chip(lx, ly, 190, 32)}'
                   f'<circle cx="{lx + 16}" cy="{ly + 16}" r="5" fill="{PALETTE[i]}"/>'
                   f'<text x="{lx + 30}" y="{ly + 21}" class="v" font-size="13" font-weight="600">{escape(name)}</text>'
                   f'<text x="{lx + 176}" y="{ly + 21}" class="m" text-anchor="end">{size / total:.1%}</text>')
    body = f"""<g>
  <text x="26" y="40" class="lbl">TOP LANGUAGES</text>
  <clipPath id="bar"><rect x="{bx}" y="{by}" width="{bw}" height="12" rx="6"/></clipPath>
  <rect x="{bx}" y="{by}" width="{bw}" height="12" rx="6" fill="#fff" fill-opacity=".06"/>
  <g clip-path="url(#bar)">{bar}</g>
  {legend}
</g>"""
    blobs = [(400, 230, 130, "#db2777", .4), (30, 20, 110, "#0ea5e9", .45)]
    return frame(w, h, blobs, body)


def main():
    user, counts, today = fetch()
    os.makedirs(OUT, exist_ok=True)
    for name, svg in [("contributions", contributions_card(user, counts, today)),
                      ("stats", stats_card(user)),
                      ("languages", languages_card(user))]:
        with open(os.path.join(OUT, f"{name}.svg"), "w", encoding="utf-8") as f:
            f.write(svg)
    print("wrote cards to", OUT)


if __name__ == "__main__":
    main()
