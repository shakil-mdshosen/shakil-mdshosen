"""Build the SVG graphics for the profile README.

Writes into assets/:
  hero-{dark,light}.svg        animated header
  skyline-{dark,light}.svg     contribution calendar as an isometric skyline
  card-<name>-{dark,light}.svg project cards

Needs GITHUB_TOKEN (any token that can read public data). Standard library only.
"""
import datetime as dt
import json
import math
import os
import sys
import urllib.request
from html import escape
from pathlib import Path

USER = "shakil-mdshosen"
OUT = Path(__file__).resolve().parent.parent / "assets"

SANS = "'Segoe UI',-apple-system,BlinkMacSystemFont,'Helvetica Neue',Arial,sans-serif"
MONO = "'JetBrains Mono','SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"
BENGALI = "'Noto Sans Bengali','Nirmala UI','Kohinoor Bangla','Bangla Sangam MN','Vrinda',sans-serif"

THEMES = {
    "dark": dict(
        bg1="#070b16", bg2="#0f1b3d", text="#f8fafc", sub="#cbd5e1", muted="#64748b",
        dim="#94a3b8", line="#1e293b", panel="#0b1222", panel_stroke="#1e2a44",
        glow1="#2563eb", glow2="#7c3aed", accent="#38bdf8", accent2="#a78bfa", accent3="#f472b6",
        tile="#131f3a", tile_stroke="#233558", chip="#111c33", chip_stroke="#24375e",
        grid_op="0.05", grid_col="#ffffff",
    ),
    "light": dict(
        bg1="#f8fafc", bg2="#e6edff", text="#0f172a", sub="#334155", muted="#64748b",
        dim="#475569", line="#e2e8f0", panel="#ffffff", panel_stroke="#d7def0",
        glow1="#93c5fd", glow2="#c4b5fd", accent="#0284c7", accent2="#7c3aed", accent3="#db2777",
        tile="#e8edf7", tile_stroke="#d3dbeb", chip="#ffffff", chip_stroke="#cbd5e1",
        grid_op="0.06", grid_col="#0f172a",
    ),
}


# --------------------------------------------------------------------------- data

def graphql(query, variables=None):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables or {}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-graphics-builder"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        sys.exit(f"GraphQL error: {payload['errors']}")
    return payload["data"]


def fetch_calendar():
    q = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""
    cal = graphql(q, {"login": USER})["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], cal["weeks"]


def streaks(days):
    counts = [d["contributionCount"] for d in days]
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if counts and counts[i] == 0:  # today not counted yet
        i -= 1
    current = 0
    while i >= 0 and counts[i]:
        current += 1
        i -= 1
    return current, longest


# --------------------------------------------------------------------------- helpers

def text_width(s, size, mono=False):
    return len(s) * size * (0.6 if mono else 0.58)


def wrap(s, max_chars):
    lines, cur = [], ""
    for word in s.split():
        if len(cur) + len(word) + (1 if cur else 0) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = f"{cur} {word}" if cur else word
    if cur:
        lines.append(cur)
    return lines


def mix(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02x}" for x, y in zip(a, b))


def shade(c, f):
    return mix(c, "#000000", f) if f > 0 else mix(c, "#ffffff", -f)


def background(t, w, h, rx=18):
    return f"""
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{t['bg1']}"/><stop offset="1" stop-color="{t['bg2']}"/>
    </linearGradient>
    <radialGradient id="g1"><stop offset="0" stop-color="{t['glow1']}" stop-opacity=".55"/><stop offset="1" stop-color="{t['glow1']}" stop-opacity="0"/></radialGradient>
    <radialGradient id="g2"><stop offset="0" stop-color="{t['glow2']}" stop-opacity=".45"/><stop offset="1" stop-color="{t['glow2']}" stop-opacity="0"/></radialGradient>
    <linearGradient id="acc" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{t['accent']}"/><stop offset=".55" stop-color="{t['accent2']}"/><stop offset="1" stop-color="{t['accent3']}"/>
    </linearGradient>
    <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse">
      <circle cx="1" cy="1" r="1" fill="{t['grid_col']}" fill-opacity="{t['grid_op']}"/>
    </pattern>
    <clipPath id="frame"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>
  </defs>
  <g clip-path="url(#frame)">
    <rect width="{w}" height="{h}" fill="url(#bg)"/>
    <rect width="{w}" height="{h}" fill="url(#dots)"/>
    <ellipse cx="{w * .82:.0f}" cy="{h * .15:.0f}" rx="{w * .32:.0f}" ry="{h * .7:.0f}" fill="url(#g1)"><animate attributeName="cx" values="{w*.82:.0f};{w*.74:.0f};{w*.82:.0f}" dur="14s" repeatCount="indefinite"/></ellipse>
    <ellipse cx="{w * .12:.0f}" cy="{h * .95:.0f}" rx="{w * .28:.0f}" ry="{h * .6:.0f}" fill="url(#g2)"><animate attributeName="cx" values="{w*.12:.0f};{w*.2:.0f};{w*.12:.0f}" dur="18s" repeatCount="indefinite"/></ellipse>
  </g>
  <rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{rx}" fill="none" stroke="{t['panel_stroke']}"/>"""


def svg_open(w, h, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label)}">')


# --------------------------------------------------------------------------- hero

TERMINAL = [
    ("cmd", "whoami"),
    ("out", "shakil · steward @ meta.wikimedia · admin @ bn.wikipedia"),
    ("cmd", "ls ~/projects"),
    ("out", "dtoc/  live/  xwiki/  AdminHelperBOT/  WikiMonitorBOT/"),
    ("cmd", "cat focus.txt"),
    ("out", "bots · Toolforge tools · Bangla content · cross-wiki safety"),
]

CHIPS = ["Wikimedia Steward", "bnwiki admin & oversighter", "WMBD Treasurer"]


def hero(t):
    W, H = 1200, 400
    s = [svg_open(W, H, "Shakil Hosen — Wikimedia Steward and open-knowledge technologist"), background(t, W, H)]
    s.append(f"""
  <style>
    .sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}} .bn{{font-family:{BENGALI}}}
    .up{{animation:up .9s cubic-bezier(.2,.7,.2,1) backwards}}
    @keyframes up{{from{{opacity:0;transform:translateY(14px)}}to{{opacity:1;transform:none}}}}
    .blink{{animation:bl 1s steps(1) infinite}} @keyframes bl{{50%{{opacity:0}}}}
  </style>""")

    # orbits behind the terminal
    s.append(f"""
  <g fill="none" stroke="{t['accent']}" stroke-opacity=".18">
    <ellipse id="o1" cx="930" cy="205" rx="300" ry="120" transform="rotate(-12 930 205)"/>
    <ellipse cx="930" cy="205" rx="230" ry="165" transform="rotate(18 930 205)" stroke="{t['accent2']}"/>
  </g>
  <circle r="4" fill="{t['accent']}"><animateMotion dur="16s" repeatCount="indefinite" path="M630 205 a300 120 0 1 0 600 0 a300 120 0 1 0 -600 0" rotate="0"/></circle>
  <circle r="3" fill="{t['accent3']}"><animateMotion dur="11s" repeatCount="indefinite" path="M1160 205 a230 165 0 1 0 -460 0 a230 165 0 1 0 460 0"/></circle>""")

    # left column
    s.append(f"""
  <g class="sans">
    <g class="up" style="animation-delay:.05s">
      <rect x="64" y="70" width="10" height="10" rx="2" fill="url(#acc)"/>
      <text x="84" y="80" font-size="13" letter-spacing="3.5" fill="{t['dim']}" font-weight="600">WIKIMEDIA · TOOLFORGE · BANGLADESH</text>
    </g>
    <text x="60" y="158" font-size="74" font-weight="800" fill="url(#acc)" letter-spacing="-1.5" class="up" style="animation-delay:.15s">Shakil Hosen</text>
    <text x="64" y="204" font-size="28" fill="{t['sub']}" class="bn up" style="animation-delay:.3s">শাকিল হোসেন</text>
    <text x="64" y="250" font-size="19" fill="{t['sub']}" class="up" style="animation-delay:.45s">I keep Wikimedia projects safe and build the</text>
    <text x="64" y="276" font-size="19" fill="{t['sub']}" class="up" style="animation-delay:.5s">bots and tools that help their communities run.</text>
  </g>""")
    x = 64
    for i, c in enumerate(CHIPS):
        w = text_width(c, 13) + 28
        s.append(f"""  <g class="up" style="animation-delay:{.65 + i * .12:.2f}s">
    <rect x="{x}" y="310" width="{w:.0f}" height="30" rx="15" fill="{t['chip']}" stroke="{t['chip_stroke']}"/>
    <circle cx="{x + 14}" cy="325" r="3" fill="{[t['accent'], t['accent2'], t['accent3']][i]}"/>
    <text x="{x + 24}" y="329.5" font-size="13" fill="{t['sub']}" font-family="{SANS}">{escape(c)}</text>
  </g>""")
        x += w + 10

    # terminal
    tx, ty, tw, th = 690, 78, 456, 250
    s.append(f"""
  <g class="up" style="animation-delay:.3s">
    <rect x="{tx}" y="{ty}" width="{tw}" height="{th}" rx="14" fill="{t['panel']}" fill-opacity=".92" stroke="{t['panel_stroke']}"/>
    <path d="M{tx} {ty + 36} h{tw}" stroke="{t['panel_stroke']}"/>
    <circle cx="{tx + 20}" cy="{ty + 18}" r="5" fill="#f87171"/><circle cx="{tx + 38}" cy="{ty + 18}" r="5" fill="#fbbf24"/><circle cx="{tx + 56}" cy="{ty + 18}" r="5" fill="#34d399"/>
    <text x="{tx + tw / 2}" y="{ty + 22}" text-anchor="middle" font-size="12" fill="{t['muted']}" font-family="{MONO}">shakil@toolforge: ~</text>
  </g>""")
    begin = 1.0
    y = ty + 66
    for i, (kind, line) in enumerate(TERMINAL):
        size = 12.5
        full = ("$ " + line) if kind == "cmd" else line
        w = text_width(full, size, mono=True) + 6
        dur = max(.35, len(full) * (.045 if kind == "cmd" else .012))
        tot = begin + dur
        s.append(f"""  <clipPath id="c{i}"><rect x="{tx + 20}" y="{y - 14}" height="20" width="{w:.0f}">
    <animate attributeName="width" values="0;0;{w:.0f}" keyTimes="0;{begin / tot:.3f};1" dur="{tot:.2f}s" fill="freeze"/></rect></clipPath>""")
        if kind == "cmd":
            body = f'<tspan fill="{t["accent"]}">$</tspan> <tspan fill="{t["text"]}">{escape(line)}</tspan>'
        else:
            body = f'<tspan fill="{t["dim"]}">{escape(line)}</tspan>'
        s.append(f'  <text x="{tx + 20}" y="{y}" font-size="{size}" font-family="{MONO}" clip-path="url(#c{i})">{body}</text>')
        begin += dur + (.15 if kind == "cmd" else .45)
        y += 26 if kind == "cmd" else 34
    s.append(f"""  <g><animate attributeName="opacity" values="0;0;1" keyTimes="0;.999;1" dur="{begin:.2f}s" fill="freeze"/>
    <text x="{tx + 20}" y="{y}" font-size="12.5" font-family="{MONO}" fill="{t['accent']}">$</text>
    <rect x="{tx + 34}" y="{y - 11}" width="8" height="14" fill="{t['accent']}" class="blink"/>
  </g>
</svg>""")
    return "\n".join(s)


# --------------------------------------------------------------------------- skyline

def skyline(t, total, weeks, today):
    W, H = 1200, 430
    days = [d for w in weeks for d in w["contributionDays"]]
    peak = max((d["contributionCount"] for d in days), default=0) or 1
    active = sum(1 for d in days if d["contributionCount"])
    best = max(days, key=lambda d: d["contributionCount"]) if days else None
    current, longest = streaks(days)

    s = [svg_open(W, H, f"{total} contributions in the last year, drawn as a skyline"), background(t, W, H)]
    s.append(f"""
  <style>
    .sans{{font-family:{SANS}}} .mono{{font-family:{MONO}}}
    .tw{{transform-box:fill-box;transform-origin:50% 100%;animation:grow 1.1s cubic-bezier(.2,.8,.2,1) backwards}}
    @keyframes grow{{from{{transform:scaleY(0)}}}}
    .top{{animation:glow 5s ease-in-out infinite}}
    @keyframes glow{{0%,100%{{opacity:1}}50%{{opacity:.55}}}}
    .in{{animation:fade .8s ease backwards}} @keyframes fade{{from{{opacity:0}}}}
  </style>""")

    # stats panel
    def stat(x, y, label, value, note="", delay=0.0):
        return f"""  <g class="sans in" style="animation-delay:{delay:.2f}s">
    <text x="{x}" y="{y}" font-size="11.5" letter-spacing="2" fill="{t['muted']}" font-weight="600">{label}</text>
    <text x="{x}" y="{y + 34}" font-size="30" font-weight="700" fill="{t['text']}">{value}</text>
    <text x="{x}" y="{y + 54}" font-size="12.5" fill="{t['dim']}">{note}</text>
  </g>"""

    best_note = (dt.date.fromisoformat(best["date"]).strftime("%d %b %Y") if best and best["contributionCount"] else "")
    s.append(f"""  <g class="sans in">
    <rect x="56" y="58" width="10" height="10" rx="2" fill="url(#acc)"/>
    <text x="76" y="68" font-size="12.5" letter-spacing="3" fill="{t['dim']}" font-weight="600">CONTRIBUTIONS · LAST 12 MONTHS</text>
    <text x="54" y="150" font-size="76" font-weight="800" fill="url(#acc)" letter-spacing="-2">{total:,}</text>
  </g>""")
    s.append(stat(56, 200, "ACTIVE DAYS", active, f"of {len(days)}", .2))
    s.append(stat(206, 200, "BEST DAY", best["contributionCount"] if best else 0, best_note, .3))
    s.append(stat(56, 292, "CURRENT STREAK", f"{current}d", "days in a row", .4))
    s.append(stat(206, 292, "LONGEST STREAK", f"{longest}d", "this year", .5))
    s.append(f'  <text x="56" y="396" font-size="11" fill="{t["muted"]}" class="mono">updated {today.isoformat()} · rebuilt daily by GitHub Actions</text>')

    # isometric-ish city. week axis u, day axis v
    ux, uy, vx, vy = 12.4, 1.8, -6.5, 6.5
    ox, oy = 482, 238
    maxh = 170

    def P(a, b, lift=0.0):
        return (ox + a * ux + b * vx, oy + a * uy + b * vy - lift)

    def poly(pts, fill, extra=""):
        return f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill}"{extra}/>'

    cells = []
    for wi, w in enumerate(weeks):
        for d in w["contributionDays"]:
            cells.append((wi, d["weekday"], d))
    cells.sort(key=lambda c: (c[0] + c[1], c[1]))

    g = 0.14
    ground, towers = [], []
    for wi, di, d in cells:
        a0, a1, b0, b1 = wi + g, wi + 1 - g, di + g, di + 1 - g
        c = d["contributionCount"]
        if not c:
            ground.append(poly([P(a0, b0), P(a1, b0), P(a1, b1), P(a0, b1)], t["tile"],
                               f' stroke="{t["tile_stroke"]}" stroke-width=".6"'))
            continue
        k = math.sqrt(c / peak)
        h = 7 + maxh * k
        base = mix(t["accent"], t["accent2"], min(1, k * 1.6)) if k < .62 else mix(t["accent2"], t["accent3"], (k - .62) / .38)
        top = shade(base, -.25)
        front = shade(base, .15)
        side = shade(base, .42)
        delay = .3 + wi * .035
        label = f'{c} contribution{"s" if c != 1 else ""} on {d["date"]}'
        towers.append(f"""  <g class="tw" style="animation-delay:{delay:.2f}s"><title>{label}</title>
    {poly([P(a0, b1), P(a1, b1), P(a1, b1, h), P(a0, b1, h)], front)}
    {poly([P(a1, b0), P(a1, b1), P(a1, b1, h), P(a1, b0, h)], side)}
    {poly([P(a0, b0, h), P(a1, b0, h), P(a1, b1, h), P(a0, b1, h)], top, f' class="top" style="animation-delay:{wi * .09:.2f}s"')}
  </g>""")

    # ground slab under the grid
    n = len(weeks)
    slab = [P(-.4, -.4), P(n + .4, -.4), P(n + .4, 7.4), P(-.4, 7.4)]
    s.append(f'  {poly(slab, t["panel"], f" fill-opacity=\".55\" stroke=\"{t["panel_stroke"]}\"")}')
    s.append("  <g>" + "".join(ground) + "</g>")

    # interleave towers with ground already drawn: towers only overlap ground behind them, fine to draw after
    s.extend(towers)

    # month labels along the front edge
    last = None
    for wi, w in enumerate(weeks):
        first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != last and wi < n - 1:
            if last is not None:
                x, y = P(wi, 7.9)
                s.append(f'  <text x="{x:.0f}" y="{y + 12:.0f}" font-size="11" fill="{t["muted"]}" class="mono">{first.strftime("%b")}</text>')
            last = first.month
    s.append("</svg>")
    return "\n".join(s)


# --------------------------------------------------------------------------- cards

PROJECTS = [
    dict(slug="dtoc", kind="TOOLFORGE TOOL", title="dtoc",
         desc="Form-collection tool for Wikimedia events, with Wikimedia OAuth login, 19 question types and CSV / JSON / XLSX export.",
         tags=["Python", "Flask", "OAuth"], url="dtoc.toolforge.org"),
    dict(slug="wikimedia-live-leaderboard", kind="TOOLFORGE TOOL", title="live-leaderboard",
         desc="Real-time edit leaderboard for edit-a-thons, first used at the Dhaka Wikimedia Community Commons edit-a-thon.",
         tags=["Python", "Real-time"], url="live.toolforge.org"),
    dict(slug="AdminHelperBOT", kind="BOT · ShakilBoT", title="AdminHelperBOT",
         desc="Keeps the Bangla Wikipedia administrators' noticeboard tidy: marks handled block requests done and closes stale reports.",
         tags=["Python", "Pywikibot", "every 5 min"], url=""),
    dict(slug="xwiki", kind="TOOLFORGE TOOL", title="xwiki",
         desc="Follows one account's actions across every Wikimedia wiki via EventStreams, behind an OAuth-protected UI.",
         tags=["EventStreams", "ToolsDB", "OAuth 2.0"], url=""),
    dict(slug="WikiMonitorBOT", kind="BOT · TELEGRAM", title="WikiMonitorBOT",
         desc="Watches Wikimedia events in real time and posts alerts to Telegram chats, groups and channels.",
         tags=["Node.js", "Telegram"], url=""),
    dict(slug="twinkle-bnwiki", kind="MEDIAWIKI GADGET", title="twinkle-bnwiki",
         desc="Bangla Wikipedia's localized Twinkle, the maintenance and anti-vandalism gadget used by patrollers.",
         tags=["JavaScript", "Gadget"], url=""),
]


def card(t, p, idx):
    W, H = 560, 230
    s = [svg_open(W, H, f"{p['title']}: {p['desc']}")]
    hues = [(t["accent"], t["accent2"]), (t["accent2"], t["accent3"]), (t["accent3"], t["accent"])]
    a, b = hues[idx % 3]
    s.append(f"""  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{t['bg1']}"/><stop offset="1" stop-color="{t['bg2']}"/></linearGradient>
    <linearGradient id="acc" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>
    <radialGradient id="gl"><stop offset="0" stop-color="{a}" stop-opacity=".35"/><stop offset="1" stop-color="{a}" stop-opacity="0"/></radialGradient>
    <clipPath id="f"><rect width="{W}" height="{H}" rx="16"/></clipPath>
  </defs>
  <g clip-path="url(#f)">
    <rect width="{W}" height="{H}" fill="url(#bg)"/>
    <circle cx="{W - 40}" cy="20" r="170" fill="url(#gl)"/>
    <rect width="{W}" height="4" fill="url(#acc)"/>
  </g>
  <rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="16" fill="none" stroke="{t['panel_stroke']}"/>
  <g font-family="{SANS}">
    <text x="30" y="44" font-size="11.5" letter-spacing="2.5" font-weight="600" fill="{t['muted']}" font-family="{MONO}">{escape(p['kind'])}</text>
    <text x="30" y="82" font-size="27" font-weight="750" fill="{t['text']}">{escape(p['title'])}</text>
    <text x="{W - 30}" y="82" font-size="22" text-anchor="end" fill="url(#acc)">&#8599;</text>""")
    y = 114
    for line in wrap(p["desc"], 62)[:3]:
        s.append(f'    <text x="30" y="{y}" font-size="15" fill="{t["sub"]}">{escape(line)}</text>')
        y += 22
    x = 30
    for tag in p["tags"]:
        w = text_width(tag, 12, mono=True) + 20
        s.append(f'    <rect x="{x}" y="186" width="{w:.0f}" height="24" rx="12" fill="{t["chip"]}" stroke="{t["chip_stroke"]}"/>'
                 f'<text x="{x + 10}" y="202" font-size="12" font-family="{MONO}" fill="{t["dim"]}">{escape(tag)}</text>')
        x += w + 8
    if p["url"]:
        s.append(f'    <text x="{W - 30}" y="202" text-anchor="end" font-size="12.5" font-family="{MONO}" fill="{a}">{escape(p["url"])}</text>')
    s.append("  </g>\n</svg>")
    return "\n".join(s)


# --------------------------------------------------------------------------- main

def main():
    OUT.mkdir(exist_ok=True)
    total, weeks = fetch_calendar()
    today = dt.datetime.now(dt.timezone.utc).date()
    for name, t in THEMES.items():
        (OUT / f"hero-{name}.svg").write_text(hero(t), encoding="utf-8")
        (OUT / f"skyline-{name}.svg").write_text(skyline(t, total, weeks, today), encoding="utf-8")
        for i, p in enumerate(PROJECTS):
            (OUT / f"card-{p['slug']}-{name}.svg").write_text(card(t, p, i), encoding="utf-8")
    print(f"built graphics: {total} contributions")


if __name__ == "__main__":
    main()
