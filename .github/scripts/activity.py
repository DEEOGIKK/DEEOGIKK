#!/usr/bin/env python3
"""Build an animated contribution-activity SVG from a GitHub GraphQL calendar JSON.
usage: activity.py calendar.json out.svg username
"""
import json, sys, datetime as dt

src, out, user = sys.argv[1], sys.argv[2], sys.argv[3]
cal = json.load(open(src))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
days = [d for w in cal["weeks"] for d in w["contributionDays"]]
days.sort(key=lambda d: d["date"])
today = dt.date.today()
year = days[0]["date"][:4] if days else str(today.year)
total = cal["totalContributions"]

# streaks (days after today are ignored)
past = [d for d in days if d["date"] <= today.isoformat()]
longest = run = 0
for d in past:
    run = run + 1 if d["contributionCount"] > 0 else 0
    longest = max(longest, run)
cur = 0
for d in reversed(past):
    if d["contributionCount"] > 0:
        cur += 1
    elif d["date"] == today.isoformat():
        continue
    else:
        break
best = max((d["contributionCount"] for d in past), default=0)

weeks = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in cal["weeks"]]
n = max(len(weeks), 2)
W, H = 840, 330
L, R, T, B = 44, 24, 128, 40
cw, ch = W - L - R, H - T - B
ymax = max(max(weeks, default=1), 4)
step = 1
for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 500):
    if ymax / s <= 4:
        step = s
        break
ymax = ((ymax + step - 1) // step) * step
X = lambda i: L + cw * i / (n - 1)
Y = lambda v: T + ch - ch * v / ymax
pts = [(X(i), Y(v)) for i, v in enumerate(weeks)]

# smooth path (catmull-rom -> bezier)
def smooth(p):
    d = f"M{p[0][0]:.1f},{p[0][1]:.1f}"
    for i in range(len(p) - 1):
        p0 = p[i - 1] if i else p[i]
        p1, p2 = p[i], p[i + 1]
        p3 = p[i + 2] if i + 2 < len(p) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        c1y = min(max(c1[1], T), T + ch); c2y = min(max(c2[1], T), T + ch)
        d += f" C{c1[0]:.1f},{c1y:.1f} {c2[0]:.1f},{c2y:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d
line = smooth(pts)
area = line + f" L{pts[-1][0]:.1f},{T+ch} L{pts[0][0]:.1f},{T+ch} Z"

grid = ""
for k in range(0, ymax // step + 1):
    v = k * step; y = Y(v)
    grid += f'<line x1="{L}" x2="{W-R}" y1="{y:.1f}" y2="{y:.1f}" stroke="#ffffff" stroke-opacity=".06"/>'
    grid += f'<text x="{L-10}" y="{y+4:.1f}" text-anchor="end" class="mut">{v}</text>'

months = ""
seen = set()
for i, w in enumerate(cal["weeks"]):
    d0 = w["contributionDays"][0]["date"]
    m = d0[:7]
    if m not in seen:
        seen.add(m)
        name = dt.date.fromisoformat(d0).strftime("%b")
        months += f'<text x="{X(i):.1f}" y="{H-16}" text-anchor="middle" class="mut">{name}</text>'

tiles = [("CONTRIBUTIONS", f"{total:,}", f"in {year}"), ("CURRENT STREAK", str(cur), "days"),
         ("LONGEST STREAK", str(longest), "days"), ("BEST DAY", str(best), "contributions")]
tw = (W - 2 * 24 - 3 * 12) / 4
tile_svg = ""
for i, (lab, val, sub) in enumerate(tiles):
    x = 24 + i * (tw + 12)
    tile_svg += f'''<g class="up" style="animation-delay:{.15*i:.2f}s">
<rect x="{x:.1f}" y="56" width="{tw:.1f}" height="58" rx="10" fill="#0f1218" stroke="#22252e"/>
<text x="{x+14:.1f}" y="74" class="lab">{lab}</text>
<text x="{x+14:.1f}" y="100" class="num">{val}</text>
<text x="{x+14+len(val)*15+6:.1f}" y="100" class="mut">{sub}</text></g>'''

last = pts[-1]
svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" aria-label="Contribution activity of {user} in {year}">
<defs>
<linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff5a5a" stop-opacity=".28"/><stop offset="1" stop-color="#8b7cf6" stop-opacity="0"/></linearGradient>
<linearGradient id="stroke" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8b7cf6"/><stop offset="1" stop-color="#ff5a5a"/></linearGradient>
<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#8b7cf6" stop-opacity="0"/><stop offset=".5" stop-color="#ff5a5a"/><stop offset="1" stop-color="#8b7cf6" stop-opacity="0"/></linearGradient>
<clipPath id="frame"><rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14"/></clipPath>
</defs>
<style>
text{{font-family:'Segoe UI',Ubuntu,'Helvetica Neue',Arial,sans-serif}}
.mut{{font-size:11px;fill:#6b7080}}
.lab{{font-size:10px;letter-spacing:1.6px;fill:#8d92a3}}
.num{{font-size:24px;font-weight:700;fill:#f1f2f6}}
.ttl{{font-size:15px;font-weight:600;fill:#e6e8ef}}
.up{{animation:up .8s cubic-bezier(.2,.7,.2,1) both}}
@keyframes up{{from{{opacity:0;transform:translateY(8px)}}to{{opacity:1;transform:none}}}}
.draw{{stroke-dasharray:2400;stroke-dashoffset:2400;animation:draw 2.4s .3s ease forwards}}
@keyframes draw{{to{{stroke-dashoffset:0}}}}
.area{{opacity:0;animation:fade 1.2s 1.6s ease forwards}}
@keyframes fade{{to{{opacity:1}}}}
.dot{{opacity:0;animation:fade .4s 2.6s forwards}}
.ping{{transform-box:fill-box;transform-origin:center;animation:ping 2.4s 2.8s ease-out infinite;opacity:0}}
@keyframes ping{{0%{{opacity:.7;transform:scale(1)}}100%{{opacity:0;transform:scale(3.2)}}}}
.sweep{{animation:sweep 5s ease-in-out infinite}}
@keyframes sweep{{from{{transform:translateX(-300px)}}to{{transform:translateX({W}px)}}}}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important;opacity:1!important;stroke-dashoffset:0!important}}}}
</style>
<g clip-path="url(#frame)">
<rect width="{W}" height="{H}" fill="#0b0d12"/>
<text x="24" y="34" class="ttl">Contribution Activity</text>
<text x="{W-24}" y="34" text-anchor="end" class="mut">@{user} · {year}</text>
{tile_svg}
{grid}
{months}
<path class="area" d="{area}" fill="url(#fill)"/>
<path class="draw" d="{line}" fill="none" stroke="url(#stroke)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" pathLength="2400"/>
<circle class="ping" cx="{last[0]:.1f}" cy="{last[1]:.1f}" r="4" fill="#ff5a5a"/>
<circle class="dot" cx="{last[0]:.1f}" cy="{last[1]:.1f}" r="4" fill="#ff5a5a" stroke="#0b0d12" stroke-width="2"/>
<rect x="0" y="{H-3}" width="{W}" height="3" fill="#ffffff" opacity=".05"/>
<rect class="sweep" x="0" y="{H-3}" width="300" height="3" fill="url(#beam)"/>
</g>
<rect x=".5" y=".5" width="{W-1}" height="{H-1}" rx="14" fill="none" stroke="#22252e"/>
</svg>'''
open(out, "w").write(svg)
print("wrote", out, "total", total, "cur", cur, "longest", longest, "best", best)
