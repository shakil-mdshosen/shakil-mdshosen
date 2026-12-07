"""Draw the SVG graphics for the profile README.

Writes into assets/ (each in a dark and a light variant):
  header-*.svg          name, statement and roles
  contributions-*.svg   last 12 months of contributions as a sized-dot matrix
  card-<repo>-*.svg     project cards

Backgrounds are transparent and colours follow GitHub's Primer palette, so the
graphics sit on the page like native content. Needs GITHUB_TOKEN. Standard library only.
"""
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.request
from html import escape
from pathlib import Path

USER = "shakil-mdshosen"
OUT = Path(__file__).resolve().parent.parent / "assets"

SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
BENGALI = "'Noto Sans Bengali','Nirmala UI','Kohinoor Bangla','Bangla Sangam MN',Vrinda,sans-serif"

THEMES = {
    "dark": dict(fg="#e6edf3", fg2="#c9d1d9", muted="#8b949e", line="#30363d", faint="#21262d", accent="#58a6ff"),
    "light": dict(fg="#1f2328", fg2="#31363c", muted="#59636e", line="#d1d9e0", faint="#e8ecf0", accent="#0969da"),
}

LANG = {"Python": "#3572A5", "JavaScript": "#f1e05a", "Node.js": "#f1e05a"}


# --------------------------------------------------------------------------- data

def graphql(query, variables):
    token = os.environ.get("GITHUB_TOKEN") or sys.exit("GITHUB_TOKEN is not set")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": variables}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-graphics"},
    )
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                payload = json.load(r)
            break
        except (TimeoutError, OSError):
            if attempt == 3:
                raise
            time.sleep(5 * (attempt + 1))
    if "errors" in payload:
        sys.exit(f"GraphQL error: {payload['errors']}")
    return payload["data"]


def fetch_calendar():
    q = """query($login:String!){user(login:$login){contributionsCollection{
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"""
    cal = graphql(q, {"login": USER})["user"]["contributionsCollection"]["contributionCalendar"]
    return cal["totalContributions"], cal["weeks"]


def streaks(counts):
    longest = run = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    i = len(counts) - 1
    if counts and counts[i] == 0:  # today may not have activity yet
        i -= 1
    current = 0
    while i >= 0 and counts[i]:
        current, i = current + 1, i - 1
    return current, longest


# --------------------------------------------------------------------------- helpers

def svg(w, h, label, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(label)}" font-family="{SANS}">\n{body}\n</svg>\n')


def text(x, y, s, size, fill, **kw):
    attrs = " ".join(f'{k.replace("_", "-")}="{v}"' for k, v in kw.items())
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" {attrs}>{escape(str(s))}</text>'


def label(x, y, s, t, size=14, **kw):
    return text(x, y, s.upper(), size, t["muted"], font_family=MONO, letter_spacing="1.2", **kw)


def wrap(s, n):
    out, cur = [], ""
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > n:
            out.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return out + [cur] if cur else out


# --------------------------------------------------------------------------- header

FACTS = [
    ("Global", "Steward, all Wikimedia projects"),
    ("Bangla Wikipedia", "Administrator & oversighter"),
    ("Affiliate", "Treasurer, Wikimedia Bangladesh"),
    ("Education", "BSc EEE, Green University of Bangladesh"),
]


def header(t):
    W, H = 1200, 340
    b = [
        f'<rect x="0" y="31" width="10" height="10" fill="{t["accent"]}"/>',
        label(22, 41, "Wikimedia Steward  ·  Bangladesh", t, 15),
        text(-4, 138, "Shakil Hosen", 88, t["fg"], font_weight="600", letter_spacing="-3"),
        text(0, 190, "শাকিল হোসেন", 28, t["muted"], font_family=BENGALI),
        text(0, 262, "Trust & safety across Wikimedia projects, and", 26, t["fg2"]),
        text(0, 298, "the bots and tools that help communities run.", 26, t["fg2"]),
    ]
    x, y = 730, 22
    for i, (k, v) in enumerate(FACTS):
        b.append(f'<path d="M{x} {y}H{W}" stroke="{t["line"]}"/>')
        b.append(label(x, y + 28, k, t, 13))
        b.append(text(x, y + 58, v, 20, t["fg"]))
        y += 74
    b.append(f'<path d="M{x} {y}H{W}" stroke="{t["line"]}"/>')
    return svg(W, H, "Shakil Hosen — Wikimedia Steward, Bangla Wikipedia administrator, Treasurer of Wikimedia Bangladesh", "\n".join(b))


# --------------------------------------------------------------------------- contributions

def contributions(t, total, weeks, today):
    W, H = 1200, 360
    days = [d for w in weeks for d in w["contributionDays"]]
    counts = [d["contributionCount"] for d in days]
    peak = max(counts, default=0) or 1
    active = sum(1 for c in counts if c)
    best = max(days, key=lambda d: d["contributionCount"])
    current, longest = streaks(counts)

    x0, y0, step = 70, 84, 20.4
    radius = lambda c: 1.6 if not c else 2.6 + 5.4 * math.sqrt(c / peak)

    b = [
        text(0, 22, "Contributions", 19, t["fg"], font_weight="600"),
        text(132, 22, f"last 12 months · updated {today.isoformat()}", 19, t["muted"]),
    ]
    # size legend, right-aligned
    lx = W - 8
    b.append(text(lx, 22, "More", 14, t["muted"], text_anchor="end", font_family=MONO))
    lx -= 54
    for c in (peak, peak * .4, peak * .1, 0):
        r = radius(c)
        b.append(f'<circle cx="{lx}" cy="17" r="{r:.1f}" fill="{t["accent"] if c else t["line"]}"/>')
        lx -= 18
    b.append(text(lx - 4, 22, "Less", 14, t["muted"], text_anchor="end", font_family=MONO))

    for d, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        b.append(text(0, y0 + d * step + 5, name, 14, t["muted"], font_family=MONO))

    last_month = None
    for wi, w in enumerate(weeks):
        first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != last_month:
            if last_month is not None and wi < len(weeks) - 2:
                b.append(text(x0 + wi * step - 6, y0 - 26, first.strftime("%b"), 14, t["muted"], font_family=MONO))
            last_month = first.month
        for d in w["contributionDays"]:
            c = d["contributionCount"]
            cx, cy = x0 + wi * step, y0 + d["weekday"] * step
            if c:
                k = math.sqrt(c / peak)
                tip = f'{c} contribution{"s" if c != 1 else ""} on {d["date"]}'
                b.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius(c):.1f}" fill="{t["accent"]}" '
                         f'fill-opacity="{.5 + .5 * k:.2f}"><title>{tip}</title></circle>')
            else:
                b.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.6" fill="{t["line"]}"/>')

    y = y0 + 6 * step + 34
    b.append(f'<path d="M0 {y}H{W}" stroke="{t["line"]}"/>')
    best_date = dt.date.fromisoformat(best["date"]).strftime("%-d %b" if os.name != "nt" else "%#d %b")
    stats = [
        (f"{total:,}", "Contributions"),
        (f"{active}", "Active days"),
        (f"{best['contributionCount']}", f"Best day, {best_date}"),
        (f"{current}d", "Current streak"),
        (f"{longest}d", "Longest streak"),
    ]
    col = W / len(stats)
    for i, (v, k) in enumerate(stats):
        x = i * col
        if i:
            b.append(f'<path d="M{x - 24:.0f} {y + 22}V{y + 84}" stroke="{t["line"]}"/>')
        b.append(text(f"{x:.0f}", y + 64, v, 44, t["fg"], font_weight="600", letter_spacing="-1.5"))
        b.append(label(f"{x:.0f}", y + 92, k, t, 13))
    return svg(W, H, f"{total} contributions in the last 12 months", "\n".join(b))


# --------------------------------------------------------------------------- cards

PROJECTS = [
    dict(repo="dtoc", kind="Toolforge tool", title="dtoc",
         desc="Form-collection tool for Wikimedia events, with Wikimedia OAuth login, 19 question types and CSV, JSON and XLSX export.",
         lang="Python", tags=["Flask", "OAuth"], url="dtoc.toolforge.org"),
    dict(repo="wikimedia-live-leaderboard", kind="Toolforge tool", title="Live leaderboard",
         desc="Real-time edit leaderboard for edit-a-thons, first used at the Dhaka Wikimedia Community Commons edit-a-thon.",
         lang="Python", tags=["Real-time"], url="live.toolforge.org"),
    dict(repo="AdminHelperBOT", kind="Bot · ShakilBoT", title="AdminHelperBOT",
         desc="Keeps the Bangla Wikipedia administrators' noticeboard current: marks handled block requests done and closes stale reports.",
         lang="Python", tags=["Pywikibot"], url=""),
    dict(repo="xwiki", kind="Toolforge tool", title="xwiki",
         desc="Follows one account's actions across every Wikimedia wiki through EventStreams, behind an OAuth-protected interface.",
         lang="Python", tags=["EventStreams", "ToolsDB"], url=""),
    dict(repo="WikiMonitorBOT", kind="Bot · Telegram", title="WikiMonitorBOT",
         desc="Watches Wikimedia events in real time and posts alerts to Telegram chats, groups and channels.",
         lang="JavaScript", tags=["Node.js"], url=""),
    dict(repo="twinkle-bnwiki", kind="MediaWiki gadget", title="Twinkle for Bangla Wikipedia",
         desc="The localized maintenance and anti-vandalism gadget used by Bangla Wikipedia patrollers.",
         lang="JavaScript", tags=["Gadget"], url=""),
]


def card(t, p):
    W, H = 440, 184
    b = [
        f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="6" fill="none" stroke="{t["line"]}"/>',
        label(22, 34, p["kind"], t, 11),
        text(22, 64, p["title"], 19, t["fg"], font_weight="600", letter_spacing="-.3"),
        text(W - 22, 64, "↗", 16, t["muted"], text_anchor="end"),
    ]
    y = 92
    for line in wrap(p["desc"], 56)[:3]:
        b.append(text(22, y, line, 13.5, t["muted"]))
        y += 20
    b.append(f'<circle cx="27" cy="158" r="5" fill="{LANG[p["lang"]]}"/>')
    b.append(text(39, 162.5, "  ·  ".join([p["lang"]] + p["tags"]), 12.5, t["muted"]))
    if p["url"]:
        b.append(text(W - 22, 162.5, p["url"], 12, t["accent"], text_anchor="end", font_family=MONO))
    return svg(W, H, f"{p['title']}: {p['desc']}", "\n".join(b))


# --------------------------------------------------------------------------- main

def main():
    total, weeks = fetch_calendar()  # fetch first: a failed run leaves the old graphics in place
    OUT.mkdir(exist_ok=True)
    for old in OUT.glob("*.svg"):
        old.unlink()
    today = dt.datetime.now(dt.timezone.utc).date()
    for name, t in THEMES.items():
        (OUT / f"header-{name}.svg").write_text(header(t), encoding="utf-8")
        (OUT / f"contributions-{name}.svg").write_text(contributions(t, total, weeks, today), encoding="utf-8")
        for p in PROJECTS:
            (OUT / f"card-{p['repo']}-{name}.svg").write_text(card(t, p), encoding="utf-8")
    print(f"built graphics: {total} contributions")


if __name__ == "__main__":
    main()
