#!/usr/bin/env python3
"""Draw every image in assets/, in a dark and a light version.

Content comes from scripts/profile.json. The contribution mosaic reads the
calendar from the GitHub GraphQL API when GITHUB_TOKEN is set, and from the
cached scripts/data/contributions.json otherwise.

    python scripts/build.py
"""
import datetime as dt
import json
import math
import os
import random
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape

from girih import GIRIH, hankin, lie_flat, path_d, star8, tiling_488, transform, turtle
from textpath import SHEET, Typeface, text

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
CACHE = HERE / "data" / "contributions.json"

THEMES = {
    # Night: lapis ground, gilded strapwork, mirror facets (Lahore's ayina-kari).
    "dark": dict(
        ground="#0A1230", panel="#0E1838", edge="#1E2B5E", line="#2F4BB4",
        gold="#E3BA5F", turq="#56D3C7", text="#EEF1FA", soft="#C3CAE3", muted="#8D98C2",
        facet="#A9BBFF", glint="#FFE9B0", glint_peak=.5, strap=True, l1="#22388F", l2="#3D61E0",
        empty="#2A3A78", header="#EEF1FA",
    ),
    # Day: white marble with lapis and malachite inlay (pietra dura).
    "light": dict(
        ground="#F4F5F8", panel="#FFFFFF", edge="#D8DDEA", line="#2B49B8",
        gold="#A8781C", turq="#0E8A7F", text="#0F1A3D", soft="#2E3A63", muted="#5A648C",
        facet="#2B49B8", glint="#D9A93F", glint_peak=.4, strap=False, l1="#B9C6F2", l2="#5A78D8",
        empty="#C9D1EA", header="#0F1A3D",
    ),
}

KUFI = Typeface("ReemKufi.ttf", 600)
KUFI_MED = Typeface("ReemKufi.ttf", 500)
READEX = Typeface("ReadexPro.ttf", 380)
READEX_MED = Typeface("ReadexPro.ttf", 500)
NASTALIQ = Typeface("NotoNastaliqUrdu.ttf", 500)

STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(w, h, title, body, style=""):
    t = escape(title)
    css = f"<style>{style}{STILL}</style>" if style else ""
    glyphs = SHEET.flush()
    defs = f"<defs>{glyphs}</defs>" if glyphs else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}" role="img" aria-label="{t}"><title>{t}</title>{css}{defs}{body}</svg>')


def panel(w, h, t, r):
    return f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{r}" fill="{t["panel"]}" stroke="{t["edge"]}" stroke-width="1.5"/>'


def ornament(cx, cy, r, color, width=1.4):
    """Small eight-pointed star, the recurring mark of the design."""
    return f'<path d="{path_d(star8(cx, cy, r))}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round"/>'


# ---------------------------------------------------------------- hero

def hero(t, p):
    W, H = 1000, 460
    fx, fy, side = 812, 230, 60
    rng = random.Random(1133)
    tones = [[] for _ in range(5)]
    bands = 28
    glints = [[] for _ in range(bands)]
    lines = []
    for kind, poly in tiling_488(-fx + 300, -fy - 40, W - fx + 40, H - fy + 40, side):
        cx = sum(x for x, _ in poly) / len(poly)
        cy = sum(y for _, y in poly) / len(poly)
        if cx + fx < 300 or cx + fx > W + 60 or cy + fy < -60 or cy + fy > H + 60:
            continue
        star, facets = hankin(poly, 67.5)
        dist = math.hypot(cx, cy)
        lines.append((dist, path_d(transform(star, 1, fx, fy), nd=1)))
        for f in facets:
            pts = transform(f, 1, fx, fy)
            d = path_d(pts, nd=0)
            tones[rng.randrange(5)].append(d)
            if rng.random() < .42:
                mx = sum(x for x, _ in pts) / len(pts)
                my = sum(y for _, y in pts) / len(pts)
                k = int((mx - 330) / 700 * bands * .82 + my / H * bands * .18 + rng.uniform(-2.2, 2.2))
                glints[max(0, min(bands - 1, k))].append(d)

    lines.sort()
    reach = max(d for d, _ in lines) or 1
    outer, inner = [], []
    strap = t["strap"]
    for dist, d in lines:
        delay = .1 + dist / reach * 1.0
        focal = dist < 1
        color = t["gold"] if focal else t["line"]
        attrs = f'pathLength="1" class="ln" style="animation-delay:{delay:.2f}s"'
        if focal:
            outer.append(f'<path d="{d}" fill="{t["gold"]}" fill-opacity=".12" stroke="none"/>')
        if strap:
            outer.append(f'<path d="{d}" stroke="{color}" stroke-width="{6.5 if focal else 5.5}" {attrs}/>')
            inner.append(f'<path d="{d}" stroke="{t["ground"]}" stroke-width="{2.6 if focal else 2.4}" {attrs}/>')
        else:
            outer.append(f'<path d="{d}" stroke="{color}" stroke-width="{2.6 if focal else 1.5}" stroke-opacity="{1 if focal else .7}" {attrs}/>')

    opac = [.025, .05, .08, .11, .15]
    facet_layer = "".join(
        f'<path d="{"".join(ds)}" fill="{t["facet"]}" fill-opacity="{opac[i]}"/>' for i, ds in enumerate(tones))
    glint_layer = "".join(
        f'<path class="gl g{i}" d="{"".join(ds)}" fill="{t["glint"]}"/>' for i, ds in enumerate(glints) if ds)
    glint_css = "".join(f".g{i}{{animation-delay:{2.3 + i * .065:.3f}s}}" for i in range(bands))

    focal_glow = (f'<radialGradient id="glow" cx="{fx}" cy="{fy}" r="240" gradientUnits="userSpaceOnUse">'
                  f'<stop offset="0" stop-color="{t["gold"]}" stop-opacity=".22"/>'
                  f'<stop offset="1" stop-color="{t["gold"]}" stop-opacity="0"/></radialGradient>')
    fade = ('<linearGradient id="fade" x1="520" x2="740" y1="0" y2="0" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset="1" stop-color="#fff"/></linearGradient>'
            f'<mask id="m" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
            f'<rect width="{W}" height="{H}" fill="url(#fade)"/></mask>'
            f'<clipPath id="c"><rect width="{W}" height="{H}" rx="22"/></clipPath>')

    x0 = 64
    words = [
        text(NASTALIQ, p["name_urdu"], x0, 116, 40, t["gold"]),
        text(KUFI, p["name"][0], x0 - 4, 218, 96, t["text"], tracking=-8),
        text(KUFI, p["name"][1], x0 - 4, 306, 96, t["text"], tracking=-8),
        text(READEX, p["role"], x0, 358, 20.5, t["text"]),
        text(READEX, p["focus"], x0, 386, 20.5, t["muted"]),
        ornament(x0 + 7, 418, 7.5, t["gold"]),
        text(READEX_MED, p["place"], x0 + 24, 424, 15.5, t["soft"]),
    ]
    marble = ""
    if t["ground"] == THEMES["light"]["ground"]:
        veins = random.Random(7)
        for _ in range(7):
            y = veins.uniform(-40, H + 40)
            marble += (f'<path d="M-20 {y:.0f}C{veins.uniform(150, 400):.0f} {y + veins.uniform(-90, 90):.0f} '
                       f'{veins.uniform(500, 800):.0f} {y + veins.uniform(-120, 120):.0f} 1020 {y + veins.uniform(-60, 60):.0f}" '
                       f'fill="none" stroke="#C9CFDD" stroke-opacity=".5" stroke-width="{veins.uniform(.6, 1.8):.1f}"/>')

    style = (".ln{fill:none;stroke-linejoin:round;stroke-dasharray:1;animation:draw 1.7s cubic-bezier(.3,.7,.2,1) backwards}"
             "@keyframes draw{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}"
             ".fc{animation:fade 1.4s ease-out .9s backwards}@keyframes fade{from{opacity:0}}"
             f".gl{{opacity:0;animation:glint 9s ease-in-out infinite}}"
             f"@keyframes glint{{0%,13%,100%{{opacity:0}}5%{{opacity:{t['glint_peak']}}}}}" + glint_css)
    body = (f"<defs>{focal_glow}{fade}</defs><g clip-path=\"url(#c)\">"
            f'<rect width="{W}" height="{H}" fill="{t["ground"]}"/>{marble}'
            f'<rect width="{W}" height="{H}" fill="url(#glow)"/>'
            f'<g mask="url(#m)"><g class="fc">{facet_layer}</g>{glint_layer}{"".join(outer)}{"".join(inner)}</g>'
            f'{"".join(words)}</g>'
            f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="22" fill="none" stroke="{t["edge"]}" stroke-width="1.5"/>')
    return svg(W, H, f"{' '.join(p['name'])}. {p['role']} {p['focus']} {p['place']}.", body, style)


# ---------------------------------------------------------------- pieces

def header(t, title):
    W, H = 1000, 76
    word, w = KUFI_MED.place(title, 0, 52, 40, t["header"])
    x1 = w + 30
    y = 37
    body = (word +
            f'<path d="M{x1:.0f} {y - 2.5}H{W - 34}M{x1:.0f} {y + 2.5}H{W - 34}" stroke="{t["line"]}" stroke-width="1.2" stroke-opacity=".8"/>'
            + ornament(W - 16, y, 11, t["gold"], 1.6))
    return svg(W, H, title, body)


def tile_glyph(name, cx, cy, size, t):
    poly = turtle(GIRIH[name])
    star, _ = hankin(poly, 54)
    rot = lie_flat(poly)
    flat = transform(poly, rot=rot)
    xs, ys = [x for x, _ in flat], [y for _, y in flat]
    k = size / max(max(xs) - min(xs), max(ys) - min(ys))
    P, S = transform(poly, k, cx, cy, rot), transform(star, k, cx, cy, rot)
    return (f'<path d="{path_d(P)}" fill="{t["line"]}" fill-opacity=".16" stroke="{t["line"]}" stroke-width="1.6" stroke-linejoin="round"/>'
            f'<path d="{path_d(S)}" fill="none" stroke="{t["gold"]}" stroke-width="2" stroke-linejoin="round"/>')


CARD_TEXT = 16.5


def card_lines(pr):
    return READEX.wrap(pr["about"], CARD_TEXT, 500 - 72)


def card(t, pr, rows):
    W, H = 500, 190 + (rows - 1) * 24.5 + 74
    body = [panel(W, H, t, 16), tile_glyph(pr["tile"], 70, 70, 64, t),
            text(READEX_MED, pr["kind"], W - 36, 58, 14.5, t["muted"], anchor="end"),
            text(KUFI, pr["name"], 36, 156, 34, t["text"], tracking=-4)]
    for i, ln in enumerate(card_lines(pr)):
        body.append(text(READEX, ln, 36, 190 + i * 24.5, CARD_TEXT, t["soft"]))
    x = 36
    for item in pr["stack"]:
        word, w = READEX_MED.place(item, x, H - 32, 14.5, t["turq"])
        body.append(word)
        x += w + 20
    return svg(W, H, f'{pr["name"]}: {pr["about"]}', "".join(body))


def toolkit(t, p):
    W = 1000
    col_w = (W - 80) / len(p["toolkit"])
    rows = max(len(g["items"]) for g in p["toolkit"])
    H = 196 + 30 * (rows - 1) + 48
    body = [panel(W, H, t, 18)]
    x = 40
    for i, lang in enumerate(p["languages"]):
        word, w = KUFI_MED.place(lang, x, 78, 34, t["text"])
        body.append(word)
        x += w
        if i < len(p["languages"]) - 1:
            body.append(ornament(x + 22, 66, 7, t["gold"]))
            x += 44
    body.append(f'<path d="M40 112H{W - 40}" stroke="{t["edge"]}" stroke-width="1.5"/>')
    for c, group in enumerate(p["toolkit"]):
        cx = 40 + c * col_w
        body.append(text(KUFI_MED, group["title"], cx, 160, 22, t["gold"]))
        for r, item in enumerate(group["items"]):
            body.append(text(READEX, item, cx, 196 + r * 30, 17, t["soft"]))
    title = "Languages: " + ", ".join(p["languages"]) + ". " + " ".join(
        f'{g["title"]}: {", ".join(g["items"])}.' for g in p["toolkit"])
    return svg(W, H, title, "".join(body))


def button(t, link):
    W, H = 320, 60
    body = (f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="12" fill="{t["panel"]}" stroke="{t["line"]}" stroke-width="1.5"/>'
            + ornament(36, 30, 9, t["gold"], 1.6)
            + text(READEX_MED, link["label"], 60, 37, 19, t["text"]))
    return svg(W, H, link["label"], body)


# ---------------------------------------------------------------- contributions

QUERY = """query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{
totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def fetch_calendar(login):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return json.loads(CACHE.read_text())
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    try:
        cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    except Exception as err:  # keep the last good calendar rather than fail the build
        print(f"calendar fetch failed ({err}); using {CACHE.name}")
        return json.loads(CACHE.read_text())
    days = [{"date": d["date"], "count": d["contributionCount"], "level": LEVELS[d["contributionLevel"]]}
            for w in cal["weeks"] for d in w["contributionDays"]]
    data = {"source": "github", "total": cal["totalContributions"], "days": days}
    CACHE.write_text(json.dumps(data, indent=0))
    return data


def levels(days):
    if all("level" in d for d in days):
        return [d["level"] for d in days]
    nz = sorted(d["count"] for d in days if d["count"])
    q = [nz[int(len(nz) * f)] for f in (.25, .5, .75)] if nz else [1, 1, 1]
    return [0 if not d["count"] else 1 + sum(d["count"] > x for x in q) for d in days]


def streaks(days):
    best = run = 0
    for d in days:
        run = run + 1 if d["count"] else 0
        best = max(best, run)
    return best


def mosaic(t, cal):
    W, H = 1000, 300
    days = cal["days"]
    lv = levels(days)
    first = dt.date.fromisoformat(days[0]["date"])
    offset = (first.weekday() + 1) % 7  # GitHub weeks start on Sunday
    cols = math.ceil((len(days) + offset) / 7)
    pitch = min(17.6, (W - 72) / cols)
    gx, gy = 36 + (W - 72 - pitch * cols) / 2 + pitch / 2, 132
    fills = {0: None, 1: t["l1"], 2: t["l2"], 3: t["turq"], 4: t["gold"]}
    by_col = [[] for _ in range(cols)]
    for i, (d, level) in enumerate(zip(days, lv)):
        c, r = divmod(i + offset, 7)
        x, y = gx + c * pitch, gy + r * pitch
        if level:
            by_col[c].append(f'<use href="#s" x="{x:.1f}" y="{y:.1f}" fill="{fills[level]}"/>')
        else:
            by_col[c].append(f'<use href="#s" x="{x:.1f}" y="{y:.1f}" fill="none" stroke="{t["empty"]}" stroke-width=".9"/>')
    grid = "".join(f'<g class="cw" style="animation-delay:{.15 + c * .02:.2f}s">{"".join(g)}</g>' for c, g in enumerate(by_col))

    months, seen = [], set()
    for i, d in enumerate(days):
        day = dt.date.fromisoformat(d["date"])
        c = (i + offset) // 7
        if day.day <= 7 and (day.year, day.month) not in seen and c < cols - 1:
            seen.add((day.year, day.month))
            months.append(text(READEX, day.strftime("%b"), gx + c * pitch - pitch / 2, 112, 12.5, t["muted"]))

    busiest = max(days, key=lambda d: d["count"])
    bday = dt.date.fromisoformat(busiest["date"])
    last = dt.date.fromisoformat(days[-1]["date"])
    stat_a = f"Longest streak: {streaks(days)} days"
    stat_b = f"Busiest day: {bday.day} {bday:%B}, {busiest['count']} contributions"
    total = f"{cal['total']} contributions in the last year"

    more, more_w = READEX.place("More", W - 36, 275, 12.5, t["muted"], anchor="end")
    right = W - 36 - more_w - 16
    legend = [more]
    for k in range(5):
        x = right - (4 - k) * 20
        legend.append(f'<use href="#s" x="{x:.1f}" y="270" ' + (
            f'fill="none" stroke="{t["empty"]}" stroke-width=".9"/>' if k == 0 else f'fill="{fills[k]}"/>'))
    legend.append(text(READEX, "Fewer", right - 4 * 20 - 16, 275, 12.5, t["muted"], anchor="end"))

    r = pitch / 2 * .96
    body = (f'<defs><path id="s" d="{path_d(star8(0, 0, r), nd=2)}" stroke-linejoin="round"/></defs>'
            + panel(W, H, t, 18)
            + text(KUFI_MED, total, 36, 62, 28, t["text"])
            + text(READEX, stat_a, W - 36, 50, 15, t["soft"], anchor="end")
            + text(READEX, stat_b, W - 36, 74, 15, t["soft"], anchor="end")
            + "".join(months) + grid
            + text(READEX, f"Updated {last.day} {last:%b %Y}", 36, 275, 12.5, t["muted"])
            + "".join(legend))
    style = ".cw{animation:rise .6s ease-out backwards}@keyframes rise{from{opacity:0}}"
    return svg(W, H, f"{total}. {stat_a}. {stat_b}.", body, style)


# ---------------------------------------------------------------- main

def main():
    p = json.loads((HERE / "profile.json").read_text())
    cal = fetch_calendar(p["login"])
    ASSETS.mkdir(exist_ok=True)
    out = {}
    for name, t in THEMES.items():
        out[f"hero-{name}.svg"] = hero(t, p)
        for title, slug in (("Selected work", "work"), ("Toolkit", "toolkit"), ("The year in tiles", "year")):
            out[f"h-{slug}-{name}.svg"] = header(t, title)
        rows = max(len(card_lines(pr)) for pr in p["projects"])
        for pr in p["projects"]:
            out[f"card-{pr['slug']}-{name}.svg"] = card(t, pr, rows)
        out[f"toolkit-{name}.svg"] = toolkit(t, p)
        out[f"year-{name}.svg"] = mosaic(t, cal)
        for link in p["links"]:
            out[f"btn-{link['slug']}-{name}.svg"] = button(t, link)
    for f, s in out.items():
        (ASSETS / f).write_text(s)
    print(f"wrote {len(out)} files to {ASSETS}, {sum(len(s) for s in out.values()) // 1024} KB")


if __name__ == "__main__":
    main()
