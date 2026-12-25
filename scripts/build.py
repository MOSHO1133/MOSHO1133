#!/usr/bin/env python3
"""Draw every image in assets/ for the profile README.

Content comes from scripts/profile.json. GitHub numbers come from the
GraphQL API when GITHUB_TOKEN is set, and from scripts/data/github.json
otherwise.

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
CACHE = HERE / "data" / "github.json"
ICONS = json.loads((HERE / "icons.json").read_text())

# Night lapis, gilded strapwork and Van Gogh blues.
C = dict(
    night="#050A1C", panel="#0A1330", panel2="#070D24", edge="#1E2C66", line="#2F4BB4",
    gold="#F4C664", gold2="#FFE7A8", cyan="#6FE7FF", turq="#4FE0C8", violet="#9D8CFF",
    text="#F1F3FB", soft="#CDD3EC", muted="#A3ACD4",
    brush=["#14286E", "#1D3A96", "#2C55C4", "#4A7AE0", "#7EA6F2", "#BCD3FF"],
)

KUFI = Typeface("ReemKufi.ttf", 600)
KUFI_MED = Typeface("ReemKufi.ttf", 500)
READEX = Typeface("ReadexPro.ttf", 380)
READEX_MED = Typeface("ReadexPro.ttf", 500)
NASTALIQ = Typeface("NotoNastaliqUrdu.ttf", 600)

STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


def svg(w, h, title, body, style="", pad=(0, 0)):
    t = escape(title)
    glyphs = SHEET.flush()
    defs = f"<defs>{glyphs}</defs>" if glyphs else ""
    l, r = pad
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w + l + r}" height="{h}" viewBox="{-l} 0 {w + l + r} {h}" '
            f'role="img" aria-label="{t}"><title>{t}</title><style>{style}{STILL}</style>{defs}{body}</svg>')


def ornament(cx, cy, r, color, width=1.4, fill="none"):
    return (f'<path d="{path_d(star8(cx, cy, r))}" fill="{fill}" stroke="{color}" '
            f'stroke-width="{width}" stroke-linejoin="round"/>')


def lattice(W, H, side=26, opacity=.07):
    """Faint star lattice that textures every panel."""
    d = "".join(path_d(hankin(poly, 67.5)[0], nd=0) for _, poly in tiling_488(0, 0, W, H, side))
    return f'<path d="{d}" fill="none" stroke="{C["line"]}" stroke-opacity="{opacity}" stroke-width="1"/>'


def panel(W, H, title=None, sub=None, r=22, accent=None):
    body = (f'<defs><linearGradient id="pg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C["panel"]}"/>'
            f'<stop offset="1" stop-color="{C["panel2"]}"/></linearGradient>'
            f'<clipPath id="pc"><rect width="{W}" height="{H}" rx="{r}"/></clipPath></defs>'
            f'<g clip-path="url(#pc)"><rect width="{W}" height="{H}" fill="url(#pg)"/>{lattice(W, H)}')
    if accent:
        body += (f'<radialGradient id="pa" cx="{W - 60}" cy="20" r="{W * .55:.0f}" gradientUnits="userSpaceOnUse">'
                 f'<stop offset="0" stop-color="{accent}" stop-opacity=".22"/><stop offset="1" stop-color="{accent}" stop-opacity="0"/>'
                 f'</radialGradient><rect width="{W}" height="{H}" fill="url(#pa)"/>')
    body += "</g>"
    body += (f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="{r}" fill="none" '
             f'stroke="{C["edge"]}" stroke-width="1.5"/>')
    if title:
        body += ornament(46, 50, 10, C["gold"], 1.8)
        body += text(KUFI, title, 68, 61, 30, C["text"])
        if sub:
            body += text(READEX, sub, 68, 88, 16, C["soft"])
    return body


def icon(slug, x, y, size, color=None):
    """Brand logo from Simple Icons (CC0), drawn in its brand colour."""
    ic = ICONS[slug]
    hexc = "#" + ic["hex"]
    r, g, b = (int(hexc[i:i + 2], 16) for i in (1, 3, 5))
    if color is None:
        color = hexc if (0.2126 * r + 0.7152 * g + 0.0722 * b) > 70 else C["text"]
    k = size / 24
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({k:.3f})" fill="{color}" d="{ic["path"]}"/>'


def tile_glyph(name, cx, cy, size, color, fill_op=.14):
    poly = turtle(GIRIH[name])
    star, _ = hankin(poly, 54)
    rot = lie_flat(poly)
    flat = transform(poly, rot=rot)
    xs, ys = [x for x, _ in flat], [y for _, y in flat]
    k = size / max(max(xs) - min(xs), max(ys) - min(ys))
    P, S = transform(poly, k, cx, cy, rot), transform(star, k, cx, cy, rot)
    return (f'<path d="{path_d(P)}" fill="{color}" fill-opacity="{fill_op}" stroke="{color}" stroke-opacity=".55" '
            f'stroke-width="1.6" stroke-linejoin="round"/>'
            f'<path d="{path_d(S)}" fill="none" stroke="{color}" stroke-width="2.2" stroke-linejoin="round"/>')


# ================================================================ hero

def flow(x, y, vortices):
    vx, vy = 1.0, .18 * math.sin(y / 55 + x / 210)
    for cx, cy, s, r in vortices:
        dx, dy = x - cx, y - cy
        f = s * math.exp(-(dx * dx + dy * dy) / (r * r))
        vx += -dy / r * f * 3.2
        vy += dx / r * f * 3.2
    m = math.hypot(vx, vy) or 1
    return vx / m, vy / m


def ridge(x, base, waves):
    return base - sum(a * math.sin(x * f + p) for a, f, p in waves)


def hero(p):
    W, H = 1000, 580
    rng = random.Random(1133)
    mx, my, R = 770, 218, 142           # the girih moon
    sky_floor = 470
    vort = [(440, 160, 1.6, 125), (600, 230, -1.4, 100), (mx, my, 1.1, R + 80), (200, 90, 1.0, 85), (330, 345, -.9, 95), (950, 80, .8, 90)]

    # Van Gogh brushstrokes following the swirling flow field.
    strokes = [[] for _ in range(4)]
    for gy in range(-6, sky_floor, 15):
        for gx in range(-20, W + 20, 19):
            x, y = gx + rng.uniform(-6, 6), gy + rng.uniform(-5, 5)
            if math.hypot(x - mx, y - my) < R + 4:
                continue
            pts = [(x, y)]
            for _ in range(rng.randint(5, 8)):
                vx, vy = flow(x, y, vort)
                x, y = x + vx * 4.2, y + vy * 4.2
                pts.append((x, y))
            dm = math.hypot(x - mx, y - my)
            if dm < R + 46:
                col = rng.choice([C["gold"], C["gold2"], "#E9B04A"])
            else:
                shade = min(5, max(0, int((1 - y / sky_floor) * 3.2 + rng.uniform(-.8, 2.2))))
                col = C["brush"][shade]
            w = rng.choice([3.2, 3.8, 4.4, 5.0])
            strokes[rng.randrange(4)].append(
                f'<path d="M{pts[0][0]:.0f} {pts[0][1]:.0f}' + "".join(f"L{a:.0f} {b:.0f}" for a, b in pts[1:]) +
                f'" stroke="{col}" stroke-width="{w}" stroke-opacity="{rng.uniform(.6, 1):.2f}"/>')
    brush = "".join(f'<g class="bs b{i}">{"".join(s)}</g>' for i, s in enumerate(strokes))

    # Big stars with Van Gogh halos, small twinkling stars.
    halos = ""
    for i, (sx, sy, sr) in enumerate([(150, 70, 13), (300, 210, 9), (520, 60, 11), (930, 410, 8), (60, 300, 8), (640, 380, 7)]):
        rings = "".join(f'<circle cx="{sx}" cy="{sy}" r="{sr * k}" fill="none" stroke="{C["gold2"] if k < 2 else C["gold"]}" '
                        f'stroke-width="{2.4 if k < 2 else 1.8}" stroke-opacity="{1.1 - k * .22:.2f}" stroke-dasharray="{3 + k} {2 + k}"/>'
                        for k in (1, 1.7, 2.4, 3.1))
        halos += (f'<g class="halo" style="transform-origin:{sx}px {sy}px;animation-delay:-{i * 1.3:.1f}s">{rings}'
                  f'<circle cx="{sx}" cy="{sy}" r="{sr * .55}" fill="{C["gold2"]}"/></g>')
    dots = []
    for _ in range(70):
        x, y = rng.uniform(0, W), rng.uniform(0, sky_floor - 40)
        if math.hypot(x - mx, y - my) < R + 30:
            continue
        dots.append(f'<circle class="tw t{rng.randrange(4)}" cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(.8, 1.9):.1f}" fill="#FFF6DA"/>')

    # The moon: a gilded girih medallion that turns, with light running through it.
    lines, facets = [], [[] for _ in range(4)]
    for _, poly in tiling_488(-R - 60, -R - 60, R + 60, R + 60, 30):
        star, fs = hankin(poly, 67.5)
        lines.append(path_d(transform(star, 1, mx, my), nd=1))
        for f in fs:
            facets[rng.randrange(4)].append(path_d(transform(f, 1, mx, my), nd=0))
    facet_layer = "".join(f'<path d="{"".join(ds)}" fill="{C["gold"]}" fill-opacity="{op}"/>'
                          for ds, op in zip(facets, (.04, .08, .13, .19)))
    pulses = "".join(f'<path class="pl" d="{d}" pathLength="1" style="animation-delay:-{rng.uniform(0, 3.4):.2f}s"/>'
                     for d in lines[::2])
    ticks = "".join(
        f'<path d="M{mx + (R + 16) * math.cos(a):.1f} {my + (R + 16) * math.sin(a):.1f}L{mx + (R + (30 if k % 6 == 0 else 23)) * math.cos(a):.1f} '
        f'{my + (R + (30 if k % 6 == 0 else 23)) * math.sin(a):.1f}"/>'
        for k in range(72) for a in [k * math.pi / 36])
    marks = "".join(ornament(mx + (R + 46) * math.cos(k * math.pi / 6), my + (R + 46) * math.sin(k * math.pi / 6), 5, C["cyan"], 1.2)
                    for k in range(12))
    moon = (f'<circle cx="{mx}" cy="{my}" r="{R + 120}" fill="url(#moonglow)"/>'
            f'<circle cx="{mx}" cy="{my}" r="{R}" fill="url(#moondisk)"/>'
            f'<g clip-path="url(#moonclip)"><g class="spin">{facet_layer}'
            f'<path d="{"".join(lines)}" fill="none" stroke="{C["gold"]}" stroke-width="1.7" stroke-linejoin="round"/>'
            f'<g fill="none" stroke-linecap="round">{pulses}</g></g></g>'
            f'<circle cx="{mx}" cy="{my}" r="{R}" fill="none" stroke="{C["gold2"]}" stroke-width="2.4"/>'
            f'<circle cx="{mx}" cy="{my}" r="{R + 12}" fill="none" stroke="{C["gold"]}" stroke-width="1" stroke-opacity=".7"/>'
            f'<g class="ring1" stroke="{C["gold"]}" stroke-width="1.3" stroke-opacity=".85">{ticks}</g>'
            f'<g class="ring2"><circle cx="{mx}" cy="{my}" r="{R + 46}" fill="none" stroke="{C["cyan"]}" stroke-opacity=".35" '
            f'stroke-dasharray="2 7"/>{marks}</g>')

    # Margalla hills, Faisal Mosque and the city at night.
    far = [(16, .011, 1.2), (9, .027, .4), (4, .06, 2.1)]
    mid = [(14, .008, 2.9), (8, .021, .9), (3, .05, 1.7)]
    near = [(10, .006, .3), (6, .017, 2.2), (2.5, .045, .1)]

    def hill(base, waves, color, extra=""):
        pts = [(x, ridge(x, base, waves)) for x in range(-10, W + 20, 10)]
        return f'<path d="M-10 {H}' + "".join(f"L{x} {y:.1f}" for x, y in pts) + f'L{W + 20} {H}Z" fill="{color}"{extra}/>'

    hills = hill(452, far, "#0E1440") + hill(488, mid, "#090D2C") + hill(528, near, "#04071A")
    bx, by = 795, ridge(795, 488, mid) + 6
    hall = (f"M{bx - 54} {by}L{bx - 54} {by - 9}Q{bx - 17} {by - 20} {bx} {by - 66}"
            f"Q{bx + 17} {by - 20} {bx + 54} {by - 9}L{bx + 54} {by}Z")
    minarets = ""
    for dx, h in ((-86, 122), (86, 122), (-66, 106), (66, 106)):
        x = bx + dx
        minarets += (f"M{x - 2.6} {by}L{x - 2.6} {by - h}L{x} {by - h - 17}L{x + 2.6} {by - h}L{x + 2.6} {by}Z"
                     f"M{x - 5} {by - h * .7}h10v3h-10Z")
    mosque = (f'<path d="{hall}{minarets}" fill="url(#lit)" stroke="{C["gold"]}" stroke-opacity=".8" stroke-width="1.3" stroke-linejoin="round"/>'
              f'<path d="M{bx - 30} {by - 6}h60" stroke="{C["gold2"]}" stroke-opacity=".55" stroke-width="1.2" stroke-dasharray="2 4"/>')
    lights = []
    for _ in range(300):
        x = rng.uniform(0, W) if rng.random() < .5 else rng.uniform(0, 520)
        top = ridge(x, 528, near) + 7
        if top > H - 6:
            continue
        y = rng.uniform(top, H - 4)
        col = rng.choice(["#FFC56B", "#FFC56B", "#FFE2A0", "#7FE9FF"])
        lights.append(f'<circle class="tw t{rng.randrange(4)}" cx="{x:.0f}" cy="{y:.0f}" r="{rng.uniform(.6, 1.5):.1f}" fill="{col}"/>')
    lights += [f'<circle cx="{x:.0f}" cy="{ridge(x, 488, mid) + rng.uniform(3, 18):.0f}" r=".8" fill="#FFC56B" fill-opacity=".7"/>'
               for x in (rng.uniform(0, W) for _ in range(40))]

    # Words.
    x0 = 58
    name_a, _ = KUFI.place(p["name"][0], x0 - 4, 222, 98, C["text"], tracking=-8)
    name_b, _ = KUFI.place(p["name"][1], x0 - 4, 312, 98, C["text"], tracking=-8)
    gold_a, _ = KUFI.place(p["name"][0], x0 - 4, 222, 98, C["gold2"], tracking=-8)
    gold_b, _ = KUFI.place(p["name"][1], x0 - 4, 312, 98, C["gold2"], tracking=-8)
    urdu, _ = NASTALIQ.place(p["name_urdu"], x0, 112, 38, C["gold"])

    roles, role_css = [], ""
    slot, T, ry = 4.0, 4.0 * len(p["roles"]), 376
    for i, role in enumerate(p["roles"]):
        word, w = READEX_MED.place(role, x0 + 26, ry, 23, C["cyan"])
        cuts = [READEX_MED.measure(role[:k], 23) for k in range(len(role) + 1)]
        start, type_t, hold, erase_t = i * slot, 1.3, 1.9, .45
        frames = [(0, -12)]
        for k, cx in enumerate(cuts):
            frames.append((start + type_t * k / len(role), cx))
        frames.append((start + type_t + hold, cuts[-1]))
        for k in range(len(role), -1, -3):
            frames.append((start + type_t + hold + erase_t * (len(role) - k) / len(role), cuts[k]))
        frames.append((start + slot - .05, -12))
        kf_mask = "".join(f"{t / T * 100:.2f}%{{transform:translateX({c - w - 30:.1f}px)}}" for t, c in frames)
        kf_caret = "".join(f"{t / T * 100:.2f}%{{transform:translateX({c if 0 < k < len(frames) - 1 else -600:.1f}px)}}"
                           for k, (t, c) in enumerate(frames))
        base = 0 if i == 0 else -w - 42
        role_css += (f"@keyframes m{i}{{{kf_mask}100%{{transform:translateX({-w - 42:.1f}px)}}}}"
                     f"@keyframes c{i}{{{kf_caret}100%{{transform:translateX(-600px)}}}}"
                     f".m{i}{{transform:translateX({base:.1f}px);animation:m{i} {T}s step-end infinite}}"
                     f".c{i}{{transform:translateX(-600px);animation:c{i} {T}s step-end infinite}}")
        roles.append(f'<mask id="rm{i}" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
                     f'<rect class="m{i}" x="{x0 + 14}" y="{ry - 30}" width="{w + 42:.1f}" height="44" fill="#fff"/></mask>'
                     f'<g mask="url(#rm{i})">{word}</g>'
                     f'<g class="c{i}"><rect class="blink" x="{x0 + 28}" y="{ry - 21}" width="2.5" height="26" fill="{C["cyan"]}"/></g>')
    words = (f'{urdu}{name_a}{name_b}'
             f'<g mask="url(#shine)">{gold_a}{gold_b}</g>'
             + ornament(x0 + 8, ry - 8, 8, C["gold"], 1.6) + "".join(roles)
             + text(READEX, p["tagline"], x0, 420, 17, C["soft"]))

    defs = (
        f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#030716"/>'
        f'<stop offset=".55" stop-color="#0A1640"/><stop offset=".85" stop-color="#172063"/><stop offset="1" stop-color="#21246A"/></linearGradient>'
        f'<radialGradient id="moonglow"><stop offset=".45" stop-color="{C["gold"]}" stop-opacity=".35"/>'
        f'<stop offset="1" stop-color="{C["gold"]}" stop-opacity="0"/></radialGradient>'
        f'<radialGradient id="moondisk"><stop offset="0" stop-color="#2A2A5E"/><stop offset="1" stop-color="#121848"/></radialGradient>'
        f'<clipPath id="moonclip"><circle cx="{mx}" cy="{my}" r="{R - 2}"/></clipPath>'
        f'<linearGradient id="lit" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3A3170"/>'
        f'<stop offset="1" stop-color="#0B0F33"/></linearGradient>'
        f'<radialGradient id="city" cx="260" cy="590" r="420" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#FFB547" stop-opacity=".32"/>'
        f'<stop offset="1" stop-color="#FFB547" stop-opacity="0"/></radialGradient>'
        f'<clipPath id="frame"><rect width="{W}" height="{H}" rx="24"/></clipPath>'
        f'<linearGradient id="scrim" x1="0" x2="1"><stop offset="0" stop-color="#030716" stop-opacity=".88"/>'
        f'<stop offset=".42" stop-color="#030716" stop-opacity=".66"/><stop offset=".62" stop-color="#030716" stop-opacity="0"/></linearGradient>'
        f'<linearGradient id="band" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/>'
        f'<stop offset=".5" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>'
        f'<mask id="shine" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}">'
        f'<rect class="sh" x="-260" y="100" width="260" height="240" fill="url(#band)"/></mask>'
    )
    style = (
        f".bs{{fill:none;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:22 4;animation:flow 6s linear infinite}}"
        f".b1{{animation-duration:7.5s}}.b2{{animation-duration:5s;animation-direction:reverse}}.b3{{animation-duration:9s}}"
        f"@keyframes flow{{to{{stroke-dashoffset:-52}}}}"
        f".halo{{transform-box:view-box;animation:pulse 5s ease-in-out infinite}}@keyframes pulse{{50%{{transform:scale(1.12)}}}}"
        f".tw{{animation:tw 3s ease-in-out infinite}}.t1{{animation-duration:4.2s}}.t2{{animation-duration:2.4s;animation-delay:-1s}}"
        f".t3{{animation-duration:5.5s;animation-delay:-2s}}@keyframes tw{{50%{{opacity:.15}}}}"
        f".spin{{transform-box:view-box;transform-origin:{mx}px {my}px;animation:spin 140s linear infinite}}"
        f".ring1{{transform-box:view-box;transform-origin:{mx}px {my}px;animation:spin 220s linear infinite reverse}}"
        f".ring2{{transform-box:view-box;transform-origin:{mx}px {my}px;animation:spin 90s linear infinite}}"
        f"@keyframes spin{{to{{transform:rotate(360deg)}}}}"
        f".pl{{stroke:{C['cyan']};stroke-width:2.4;stroke-dasharray:.05 .95;animation:run 3.4s linear infinite}}"
        f"@keyframes run{{from{{stroke-dashoffset:1}}to{{stroke-dashoffset:0}}}}"
        f".sh{{animation:sh 7s ease-in-out infinite}}@keyframes sh{{0%{{transform:translateX(0)}}45%,100%{{transform:translateX(900px)}}}}"
        f".blink{{animation:bl 1s steps(1) infinite}}@keyframes bl{{50%{{opacity:0}}}}"
        + role_css
    )
    body = (f"<defs>{defs}</defs><g clip-path=\"url(#frame)\">"
            f'<rect width="{W}" height="{H}" fill="url(#sky)"/>{brush}{"".join(dots)}{halos}{moon}'
            f'{hills}<rect width="{W}" height="{H}" fill="url(#city)"/>{mosque}{"".join(lights)}'
            f'<rect width="{W}" height="{H}" fill="url(#scrim)"/>{words}</g>'
            f'<rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="24" fill="none" stroke="{C["edge"]}" stroke-width="1.5"/>')
    return svg(W, H, f"{' '.join(p['name'])}. {p['tagline']}", body, style)


# ================================================================ developer card

def dev_card(p, gh):
    W, H = 1000, 420
    sx, sy = 190, 205
    rng = random.Random(sum(map(ord, p["login"])))
    n = 12
    stars = ""
    for k, (rr, step) in enumerate([(118, 5), (92, 4), (66, 5), (40, 3)]):
        pts = [(sx + rr * math.cos(2 * math.pi * i * step / n - math.pi / 2),
                sy + rr * math.sin(2 * math.pi * i * step / n - math.pi / 2)) for i in range(n)]
        stars += (f'<path d="{path_d(pts)}" fill="url(#holo)" fill-opacity="{.10 + k * .05:.2f}" stroke="url(#holo)" '
                  f'stroke-width="{2.2 - k * .3:.1f}" stroke-linejoin="round"/>')
    ring_text = f"{' '.join(p['name']).upper()}   {p['login']}   NUST   PAKISTAN   "
    glyphs, ang = [], -math.pi / 2
    size, rad = 13, 142
    for ch in ring_text:
        adv = READEX_MED.measure(ch, size, tracking=120) + size * .12
        a = ang + adv / 2 / rad
        g, _ = READEX_MED.place(ch, 0, 0, size, C["gold"], anchor="middle")
        glyphs.append(f'<g transform="translate({sx + rad * math.cos(a):.1f} {sy + rad * math.sin(a):.1f}) rotate({math.degrees(a) + 90:.1f})">{g}</g>')
        ang += adv / rad
    sigil = (f'<circle cx="{sx}" cy="{sy}" r="160" fill="url(#sglow)"/>'
             f'<circle cx="{sx}" cy="{sy}" r="128" fill="none" stroke="{C["gold"]}" stroke-opacity=".6"/>'
             f'<circle cx="{sx}" cy="{sy}" r="156" fill="none" stroke="{C["gold"]}" stroke-opacity=".6"/>'
             f'<g class="spin">{stars}</g>' + ornament(sx, sy, 16, C["gold2"], 2, C["gold"]) +
             f'<g class="ring">{"".join(glyphs)}</g>')

    x0 = 400
    rows = [text(KUFI, f'@{p["login"]}', x0, 76, 34, C["text"]),
            text(READEX, "github.com/" + p["login"], x0, 102, 15, C["muted"])]
    for i, (k, v) in enumerate(p["card"]):
        y = 150 + i * 34
        rows.append(text(READEX_MED, k, x0, y, 15, C["gold"]))
        rows.append(text(READEX, v, x0 + 130, y, 17, C["text"]))

    cal = gh["calendar"]
    days = cal["days"]
    stats = [(str(len([r for r in gh["repos"] if r["name"] != p["login"]])), "public repos"),
             (str(cal["total"]), "contributions"),
             (str(streaks(days)), "day streak"),
             (str(len({r["lang"] for r in gh["repos"] if r["lang"]})), "languages")]
    strip = f'<path d="M{x0} 356H{W - 40}" stroke="{C["edge"]}" stroke-width="1.5"/>'
    cw = (W - 40 - x0) / len(stats)
    for i, (num, label) in enumerate(stats):
        strip += text(KUFI, num, x0 + i * cw, 392, 26, C["cyan"])
    for i, (num, label) in enumerate(stats):
        strip += text(READEX, label, x0 + i * cw, 412, 14, C["soft"])

    defs = (f'<defs><linearGradient id="holo" gradientUnits="userSpaceOnUse" x1="{sx - 130}" y1="{sy - 130}" x2="{sx + 130}" y2="{sy + 130}">'
            f'<stop offset="0" stop-color="#6FE7FF"/><stop offset=".33" stop-color="#9D8CFF"/><stop offset=".66" stop-color="#FF7AC6"/>'
            f'<stop offset="1" stop-color="#F4C664"/>'
            f'<animateTransform attributeName="gradientTransform" type="rotate" values="0 {sx} {sy};360 {sx} {sy}" dur="10s" repeatCount="indefinite"/>'
            f'</linearGradient><radialGradient id="sglow"><stop offset="0" stop-color="#9D8CFF" stop-opacity=".35"/>'
            f'<stop offset="1" stop-color="#9D8CFF" stop-opacity="0"/></radialGradient></defs>')
    style = (f".spin{{transform-box:view-box;transform-origin:{sx}px {sy}px;animation:spin 60s linear infinite}}"
             f".ring{{transform-box:view-box;transform-origin:{sx}px {sy}px;animation:spin 80s linear infinite reverse}}"
             f"@keyframes spin{{to{{transform:rotate(360deg)}}}}")
    body = panel(W, H, accent="#9D8CFF") + defs + sigil + "".join(rows) + strip
    return svg(W, H, f"Developer card for {' '.join(p['name'])}: " + "; ".join(f"{k}: {v}" for k, v in p["card"]), body, style)


# ================================================================ projects

CARD_TEXT = 16


def card_lines(pr):
    return READEX.wrap(pr["about"], CARD_TEXT, 500 - 72)


def project(pr, rows, delay, pad):
    W, H = 500, 186 + (rows - 1) * 23 + 78
    a = pr["accent"]
    body = [panel(W, H, r=18, accent=a),
            f'<rect class="run" x="1" y="1" width="{W - 2}" height="{H - 2}" rx="18" pathLength="1" fill="none" '
            f'stroke="{a}" style="animation-delay:-{delay:.1f}s"/>',
            tile_glyph(pr["tile"], 70, 68, 62, a)]
    kind, kw = READEX_MED.place(pr["kind"], W - 46, 62, 13.5, a, anchor="end")
    body.append(f'<rect x="{W - 58 - kw:.1f}" y="42" width="{kw + 24:.1f}" height="28" rx="14" fill="{a}" fill-opacity=".12" '
                f'stroke="{a}" stroke-opacity=".5"/>' + kind)
    body.append(text(KUFI, pr["name"], 36, 150, 32, C["text"], tracking=-4))
    for i, ln in enumerate(card_lines(pr)):
        body.append(text(READEX, ln, 36, 182 + i * 23, CARD_TEXT, C["soft"]))
    x, y = 36, H - 46
    for label, slug in pr["stack"]:
        word, w = READEX_MED.place(label, 0, 0, 13.5, C["text"])
        inset = 26 if slug else 12
        body.append(f'<rect x="{x}" y="{y}" width="{w + inset + 12:.1f}" height="26" rx="13" fill="#FFFFFF" fill-opacity=".06" '
                    f'stroke="#FFFFFF" stroke-opacity=".1"/>')
        if slug:
            body.append(icon(slug, x + 9, y + 6, 14))
        body.append(text(READEX_MED, label, x + inset, y + 17.5, 13.5, C["text"]))
        x += w + inset + 20
    style = (".run{stroke-width:2.2;stroke-dasharray:.16 .84;animation:run 7s linear infinite}"
             "@keyframes run{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}")
    return svg(W, H, f'{pr["name"]}: {pr["about"]}', "".join(body), style, pad)


# ================================================================ tech wall

def tech(p):
    W = 1000
    rows = p["stack"]
    pitch_x, pitch_y, top = 104, 104, 128
    H = top + pitch_y * len(rows) + 10
    body = [panel(W, H, "Tech stack", "Everything here has shipped in at least one of my repos.")]
    order = 0
    for r, group in enumerate(rows):
        y = top + r * pitch_y
        body.append(text(KUFI_MED, group["title"], 46, y + 44, 19, C["gold"]))
        for c, (label, slug) in enumerate(group["items"]):
            cx, cy = 300 + c * pitch_x, y + 34
            oct_ = regular_oct(cx, cy, 34)
            hexc = "#" + ICONS[slug]["hex"]
            body.append(f'<path d="{path_d(oct_)}" fill="#0E1A46" stroke="{C["line"]}" stroke-opacity=".8" stroke-width="1.4"/>'
                        f'<circle class="gl" cx="{cx}" cy="{cy}" r="30" fill="{hexc}" style="animation-delay:{order * .09:.2f}s"/>')
            body.append(icon(slug, cx - 15, cy - 15, 30))
            body.append(text(READEX, label, cx, cy + 57, 13.5, C["soft"], anchor="middle"))
            order += 1
    style = ".gl{opacity:.1;animation:gl 6s ease-in-out infinite}@keyframes gl{0%,30%,100%{opacity:.1}12%{opacity:.45}}"
    title = "; ".join(f'{g["title"]}: {", ".join(i[0] for i in g["items"])}' for g in rows)
    return svg(W, H, "Tech stack. " + title, "".join(body), style)


def regular_oct(cx, cy, r):
    return [(cx + r * math.cos(math.pi / 8 + k * math.pi / 4), cy + r * math.sin(math.pi / 8 + k * math.pi / 4)) for k in range(8)]


# ================================================================ pulse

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


def pulse(gh):
    W, H = 1000, 630
    cal = gh["calendar"]
    days = cal["days"]
    lv = levels(days)
    first = dt.date.fromisoformat(days[0]["date"])
    offset = (first.weekday() + 1) % 7
    cols = math.ceil((len(days) + offset) / 7)
    pitch = min(17.2, (W - 92) / cols)
    gx, gy = 46 + pitch / 2, 172
    fills = {1: "#2A44A8", 2: "#4C74F0", 3: C["turq"], 4: C["gold"]}
    cells = []
    for i, (d, level) in enumerate(zip(days, lv)):
        c, r = divmod(i + offset, 7)
        x, y = gx + c * pitch, gy + r * pitch
        if level:
            cls = ' class="hot"' if level == 4 else ""
            cells.append(f'<use href="#s" x="{x:.1f}" y="{y:.1f}" fill="{fills[level]}"{cls} style="animation-delay:{c * .02:.2f}s"/>')
        else:
            cells.append(f'<use href="#s" x="{x:.1f}" y="{y:.1f}" fill="none" stroke="#1A2759" stroke-opacity=".55" stroke-width=".8"/>')
    months, seen = [], set()
    for i, d in enumerate(days):
        day = dt.date.fromisoformat(d["date"])
        c = (i + offset) // 7
        if day.day <= 7 and (day.year, day.month) not in seen and c < cols - 1:
            seen.add((day.year, day.month))
            months.append(text(READEX, day.strftime("%b"), gx + c * pitch - pitch / 2, 154, 12.5, C["muted"]))

    busiest = max(days, key=lambda d: d["count"])
    bday = dt.date.fromisoformat(busiest["date"])
    last = dt.date.fromisoformat(days[-1]["date"])
    head = (text(READEX, f"{cal['total']} contributions in the last year", W - 46, 54, 16, C["text"], anchor="end")
            + text(READEX, f"Longest streak: {streaks(days)} days. Busiest day: {bday.day} {bday:%b} ({busiest['count']} contributions).",
                   W - 46, 78, 14, C["muted"], anchor="end"))

    # Weekly activity line.
    weeks = [0] * cols
    for i, d in enumerate(days):
        weeks[(i + offset) // 7] += d["count"]
    ax, ay, aw, ah = 46, 360, 500, 230
    top = (max(weeks) or 1) * 1.4
    pts = [(ax + aw * i / (cols - 1), ay + ah - 20 - (ah - 50) * v / top) for i, v in enumerate(weeks)]
    curve = f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"
    for i in range(1, len(pts)):
        p0, p1 = pts[i - 1], pts[i]
        mxp = (p0[0] + p1[0]) / 2
        curve += f"C{mxp:.1f} {p0[1]:.1f} {mxp:.1f} {p1[1]:.1f} {p1[0]:.1f} {p1[1]:.1f}"
    area = curve + f"L{pts[-1][0]:.1f} {ay + ah - 20}L{pts[0][0]:.1f} {ay + ah - 20}Z"
    peak = max(range(len(weeks)), key=lambda i: weeks[i])
    chart = (text(KUFI_MED, "Weekly activity", ax, ay + 4, 19, C["gold"])
             + "".join(f'<path d="M{ax} {ay + ah - 20 - (ah - 50) * k / 4:.1f}H{ax + aw}" stroke="{C["edge"]}" stroke-dasharray="2 5"/>' for k in range(5))
             + f'<path d="{area}" fill="url(#af)"/>'
             + f'<path d="{curve}" fill="none" stroke="{C["cyan"]}" stroke-width="6" stroke-opacity=".18"/>'
             + f'<path class="draw" d="{curve}" pathLength="1" fill="none" stroke="{C["cyan"]}" stroke-width="2.4"/>'
             + ornament(pts[peak][0], pts[peak][1], 7, C["gold2"], 1.6, C["gold"])
             + text(READEX_MED, f"Peak: {weeks[peak]} in one week", pts[peak][0] - 16, pts[peak][1] - 8, 13.5, C["gold2"], anchor="end"))

    # Language rosette: 24 kite tiles shared out by how many repos use each language.
    langs = {}
    for r in gh["repos"]:
        if r["lang"]:
            name = "Python" if r["lang"] == "Jupyter Notebook" else r["lang"]
            langs.setdefault(name, [0, "#3572A5" if name == "Python" else r["color"] or "#888"])[0] += 1
    ranked = sorted(langs.items(), key=lambda kv: -kv[1][0])
    total = sum(v[0] for _, v in ranked)
    main = ranked[:6]
    rest = sum(v[0] for _, v in ranked[6:])
    if rest:
        main.append(("Other", [rest, "#5A648C"]))
    rx, rcy, rr = 700, 482, 96
    tiles, k = [], 0
    alloc = [round(v[0] / total * 24) for _, v in main]
    alloc[0] += 24 - sum(alloc)
    for (lang, (cnt, col)), nseg in zip(main, alloc):
        for _ in range(nseg):
            a0 = 2 * math.pi * k / 24 - math.pi / 2
            a1 = a0 + 2 * math.pi / 24
            am = (a0 + a1) / 2
            kite = [(rx + 34 * math.cos(am), rcy + 34 * math.sin(am)), (rx + rr * .8 * math.cos(a0 + .02), rcy + rr * .8 * math.sin(a0 + .02)),
                    (rx + rr * math.cos(am), rcy + rr * math.sin(am)), (rx + rr * .8 * math.cos(a1 - .02), rcy + rr * .8 * math.sin(a1 - .02))]
            tiles.append(f'<path d="{path_d(kite)}" fill="{col}" stroke="{C["night"]}" stroke-width="1.5" stroke-linejoin="round"/>')
            k += 1
    legend = []
    for i, (lang, (cnt, col)) in enumerate(main):
        ly = 420 + i * 26
        legend.append(ornament(826, ly - 5, 6, col, 1.4, col) + text(READEX, lang, 840, ly, 13.5, C["soft"])
                      + text(READEX_MED, f"{round(cnt / total * 100)}%", W - 46, ly, 13.5, C["text"], anchor="end"))
    rosette = (text(KUFI_MED, "Languages by repo", 604, ay + 4, 19, C["gold"])
               + f'<g class="spin">{"".join(tiles)}</g>' + ornament(rx, rcy, 22, C["gold2"], 2, C["gold"]) + "".join(legend))

    r = pitch / 2 * .96
    body = (f'<defs><path id="s" d="{path_d(star8(0, 0, r), nd=2)}" stroke-linejoin="round"/>'
            f'<linearGradient id="af" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{C["cyan"]}" stop-opacity=".5"/>'
            f'<stop offset="1" stop-color="{C["cyan"]}" stop-opacity="0"/></linearGradient></defs>'
            + panel(W, H, "GitHub pulse", f"Checked every hour. Updated {last.day} {last:%b %Y}.")
            + head + "".join(months) + "".join(cells) + chart + rosette)
    style = (f".hot{{animation:hot 3s ease-in-out infinite}}@keyframes hot{{50%{{opacity:.55}}}}"
             f".draw{{stroke-dasharray:1;animation:draw 2.4s ease-out backwards}}@keyframes draw{{from{{stroke-dashoffset:1}}}}"
             f".spin{{transform-box:view-box;transform-origin:{rx}px {rcy}px;animation:spin 120s linear infinite}}"
             f"@keyframes spin{{to{{transform:rotate(360deg)}}}}")
    return svg(W, H, f"{cal['total']} contributions in the last year; longest streak {streaks(days)} days.", body, style)



# ================================================================ city

def mix(c1, c2, t):
    a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (c1, c2))
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def shade(c, k):
    return mix(c, "#000000", 1 - k) if k < 1 else mix(c, "#FFFFFF", k - 1)


def city(gh):
    """The contribution year as an isometric skyline strip, with a radar of what kind of work it was."""
    W, H = 1000, 640
    cal, days = gh["calendar"], gh["calendar"]["days"]
    lv = levels(days)
    first = dt.date.fromisoformat(days[0]["date"])
    offset = (first.weekday() + 1) % 7
    cols = math.ceil((len(days) + offset) / 7)
    s = 15.2
    U, V = (s, s * .52), (s, -s * .52)              # a week down-right, a weekday up-right
    ox, oy = 42, 214
    top_count = max(d["count"] for d in days) or 1
    hues = ["#3FD9C2", "#4C8CF0", "#7B6CF0", "#C46CE0", "#F28AA0", "#F4C664"]

    def hue(c):
        t = c / max(cols - 1, 1) * (len(hues) - 1)
        i = min(int(t), len(hues) - 2)
        return mix(hues[i], hues[i + 1], t - i)

    def P(c, r, h=0.0):
        return (ox + c * U[0] + r * V[0], oy + c * U[1] + r * V[1] - h)

    def poly(pts, fill, extra=""):
        return f'<path d="{path_d(pts, nd=1)}" fill="{fill}"{extra}/>'

    cells = []
    for i, (d, level) in enumerate(zip(days, lv)):
        c, r = divmod(i + offset, 7)
        cells.append((c, 6 - r, d["count"], level))
    cells.sort(key=lambda t: (t[0], -t[1]))
    g = .08
    blocks = []
    for c, r, n, level in cells:
        base = hue(c)
        h = 3 if not n else 10 + 92 * math.sqrt(n / top_count)
        if not n:
            col, k = mix(base, "#0A1330", .72), 1
        else:
            col, k = base, (.72, .86, 1.0, 1.12)[level - 1]
        c0, c1, r0, r1 = c + g, c + 1 - g, r + g, r + 1 - g
        top = [P(c0, r0, h), P(c1, r0, h), P(c1, r1, h), P(c0, r1, h)]
        left = [P(c0, r0, h), P(c1, r0, h), P(c1, r0), P(c0, r0)]
        right = [P(c1, r0, h), P(c1, r1, h), P(c1, r1), P(c1, r0)]
        part = (poly(left, shade(col, k * .62)) + poly(right, shade(col, k * .42))
                + poly(top, shade(col, k), f' stroke="{shade(col, 1.35 if n else 1.15)}" stroke-width=".7" stroke-opacity="{.8 if n else .35}"'))
        if n and level >= 3:
            x0, y0 = P(c0 + .5 - g, r0, h * .5)
            part += f'<path d="M{x0 - 3:.1f} {y0 - 1.5:.1f}l6 3" stroke="#FFF6DA" stroke-opacity=".5" stroke-width="1.2"/>'
        if n:
            part = f'<g class="up" style="animation-delay:{.3 + c * .025:.2f}s">{part}</g>'
        blocks.append(part)

    # month names along the near edge
    months, seen = [], set()
    for i, d in enumerate(days):
        day = dt.date.fromisoformat(d["date"])
        c = (i + offset) // 7
        if day.day <= 7 and (day.year, day.month) not in seen and c < cols - 2:
            seen.add((day.year, day.month))
            x, y = P(c + .5, -.45)
            months.append(text(READEX, day.strftime("%b"), x - 4, y + 12, 12.5, C["muted"], anchor="end"))

    # radar: what the year was made of
    t = gh.get("totals") or {}
    axes = [("Commits", t.get("commits", 0)), ("Issues", t.get("issues", 0)), ("Pull requests", t.get("prs", 0)),
            ("Reviews", t.get("reviews", 0)), ("Repos", t.get("repos", len(gh["repos"])))]
    cx, cy, R = 800, 200, 96

    def ang(k):
        return -math.pi / 2 + k * 2 * math.pi / 5

    def at(k, rad):
        return (cx + rad * math.cos(ang(k)), cy + rad * math.sin(ang(k)))

    rings = "".join(f'<path d="{path_d([at(k, R * j / 4) for k in range(5)])}" fill="none" stroke="{C["line"]}" '
                    f'stroke-opacity="{.25 + .1 * j}" stroke-width="1"/>' for j in range(1, 5))
    spokes = "".join(f'<path d="M{cx} {cy}L{at(k, R)[0]:.1f} {at(k, R)[1]:.1f}" stroke="{C["line"]}" stroke-opacity=".45"/>' for k in range(5))
    scale = "".join(text(READEX, lab, cx + 5, cy - R * j / 4 + 4, 10.5, C["muted"]) for j, lab in ((1, "10"), (2, "100"), (3, "1K"), (4, "10K")))
    vals = [at(k, R * min(math.log10(v + 1), 4) / 4) for k, (_, v) in enumerate(axes)]
    shape = (f'<g class="radar"><path d="{path_d(vals)}" fill="{C["gold"]}" fill-opacity=".22" stroke="{C["gold"]}" stroke-width="2.4" stroke-linejoin="round" filter="url(#rg)"/>'
             + "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.6" fill="{C["gold2"]}"/>' for x, y in vals) + "</g>")
    labels = ""
    for k, (name, v) in enumerate(axes):
        x, y = at(k, R + 26)
        anchor = "middle" if abs(x - cx) < 20 else ("start" if x > cx else "end")
        dy = -14 if k == 0 else (6 if k in (1, 4) else 16)
        labels += text(READEX_MED, name, x, y + dy, 15, C["text"], anchor=anchor)
        labels += text(KUFI_MED, f"{v:,}", x, y + dy + 20, 16, C["gold"], anchor=anchor)

    # the year in numbers, under the strip
    best = max(days, key=lambda d: d["count"])
    bday = dt.date.fromisoformat(best["date"])
    active = sum(1 for d in days if d["count"])
    stats = (text(KUFI, f"{cal['total']:,}", 50, 548, 52, C["gold"])
             + text(READEX, "contributions this year", 50, 578, 16, C["soft"])
             + text(KUFI_MED, f"{active}", 250, 548, 30, C["text"]) + text(READEX, "active days", 250, 572, 14, C["muted"])
             + text(KUFI_MED, f"{streaks(days)}", 350, 548, 30, C["text"]) + text(READEX, "day streak", 350, 572, 14, C["muted"])
             + text(KUFI_MED, f"{best['count']}", 450, 548, 30, C["text"]) + text(READEX, f"on {bday.day} {bday:%b}", 450, 572, 14, C["muted"]))
    legend = "".join(f'<rect x="{50 + i * 22}" y="600" width="16" height="10" rx="2" fill="{hues[i]}"/>' for i in range(len(hues)))
    legend += text(READEX, "colour moves with the seasons, height with the work", 50 + len(hues) * 22 + 8, 610, 12.5, C["muted"])

    rng = random.Random(7)
    stars = "".join(f'<circle class="tw" cx="{rng.uniform(20, W - 20):.0f}" cy="{rng.uniform(20, H - 20):.0f}" r="{rng.uniform(.5, 1.3):.1f}" '
                    f'fill="#FFF6DA" style="animation-delay:-{rng.uniform(0, 4):.1f}s"/>' for _ in range(60))
    body = (panel(W, H, "My year in blocks", "One block per day. The busier the day, the taller it stands.")
            + f'<defs><filter id="rg" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="4" result="b"/>'
              f'<feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter></defs>'
            + stars + "".join(blocks) + "".join(months) + rings + spokes + scale + shape + labels + stats + legend)
    style = (".up{animation:up .7s cubic-bezier(.2,.7,.2,1) backwards}@keyframes up{from{opacity:0;transform:translateY(14px)}}"
             ".radar{transform-origin:800px 200px;animation:rad 1.4s .4s cubic-bezier(.2,.7,.2,1) backwards}@keyframes rad{from{opacity:0;transform:scale(.2)}}"
             ".tw{animation:tw 4s ease-in-out infinite}@keyframes tw{50%{opacity:.15}}")
    return svg(W, H, f"My contribution year as isometric blocks: {cal['total']} contributions, with a radar of commits, issues, pull requests, reviews and repos.", body, style)


def button(link, pad):
    W, H = 320, 64
    ic = {"globe": f'<circle cx="38" cy="32" r="10" fill="none" stroke="{C["gold"]}" stroke-width="1.8"/>'
                   f'<path d="M28 32h20M38 22c-6 6-6 14 0 20M38 22c6 6 6 14 0 20" fill="none" stroke="{C["gold"]}" stroke-width="1.6"/>',
          "in": f'<rect x="28" y="22" width="20" height="20" rx="4" fill="none" stroke="{C["gold"]}" stroke-width="1.8"/>'
                f'<path d="M33 30v7M33 27v.5M37 37v-7M37 32.5c0-2 4-3 5 0v4.5" fill="none" stroke="{C["gold"]}" stroke-width="1.8" stroke-linecap="round"/>',
          "mail": f'<rect x="27" y="24" width="22" height="16" rx="2.5" fill="none" stroke="{C["gold"]}" stroke-width="1.8"/>'
                  f'<path d="M28 25.5l10 8 10-8" fill="none" stroke="{C["gold"]}" stroke-width="1.6"/>'}[link["icon"]]
    body = (f'<defs><linearGradient id="bg" x1="0" x2="1"><stop offset="0" stop-color="#101A44"/><stop offset="1" stop-color="#0A1130"/></linearGradient></defs>'
            f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="32" fill="url(#bg)" stroke="{C["gold"]}" stroke-opacity=".55" stroke-width="1.5"/>'
            f'<rect class="run" x="1" y="1" width="{W - 2}" height="{H - 2}" rx="32" pathLength="1" fill="none" stroke="{C["gold2"]}"/>'
            + ic + text(READEX_MED, link["label"], 62, 39, 19, C["text"]))
    style = (".run{stroke-width:2;stroke-dasharray:.12 .88;animation:run 5s linear infinite}"
             "@keyframes run{from{stroke-dashoffset:1}to{stroke-dashoffset:0}}")
    return svg(W, H, link["label"], body, style, pad)


def footer():
    line = "Thanks for stopping by. Got an idea? Let's build it together."
    pill = READEX.measure(line, 15.5) + 48
    W, H = 1000, 250
    rng = random.Random(9)
    near = [(9, .007, 1.3), (5, .019, .4), (2, .05, 2.2)]
    far = [(12, .01, 2.6), (6, .024, 1.1)]
    pts_f = "".join(f"L{x} {ridge(x, 160, far):.1f}" for x in range(-10, W + 20, 10))
    pts_n = "".join(f"L{x} {ridge(x, 192, near):.1f}" for x in range(-10, W + 20, 10))
    stars = "".join(f'<circle class="tw" cx="{rng.uniform(0, W):.0f}" cy="{rng.uniform(8, 130):.0f}" r="{rng.uniform(.6, 1.6):.1f}" '
                    f'fill="#FFF6DA" style="animation-delay:-{rng.uniform(0, 3):.1f}s"/>' for _ in range(70)
                    if True)
    lights = "".join(f'<circle cx="{x:.0f}" cy="{rng.uniform(ridge(x, 192, near) + 6, H - 4):.0f}" r="{rng.uniform(.6, 1.3):.1f}" fill="#FFC56B"/>'
                     for x in (rng.uniform(0, W) for _ in range(90)))
    thanks, _ = NASTALIQ.place("شکریہ", W / 2, 104, 48, C["gold"], anchor="middle")
    body = (f'<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#030716"/>'
            f'<stop offset="1" stop-color="#1A2163"/></linearGradient><clipPath id="f"><rect width="{W}" height="{H}" rx="24"/></clipPath></defs>'
            f'<g clip-path="url(#f)"><rect width="{W}" height="{H}" fill="url(#sky)"/>{stars}'
            f'<path d="M-10 {H}{pts_f}L{W + 20} {H}Z" fill="#0E1440"/><path d="M-10 {H}{pts_n}L{W + 20} {H}Z" fill="#04071A"/>{lights}'
            f'{thanks}' + f'<rect x="{W / 2 - pill / 2:.0f}" y="146" width="{pill:.0f}" height="34" rx="17" fill="#030716" fill-opacity=".7"/>'
            + text(READEX, line, W / 2, 168, 15.5, C["text"], anchor="middle")
            + f'</g><rect x=".75" y=".75" width="{W - 1.5}" height="{H - 1.5}" rx="24" fill="none" stroke="{C["edge"]}" stroke-width="1.5"/>')
    style = ".tw{animation:tw 3.4s ease-in-out infinite}@keyframes tw{50%{opacity:.15}}"
    return svg(W, H, "Shukriya. Thanks for visiting.", body, style)


# ================================================================ data

QUERY = """query($login:String!){user(login:$login){
owned:repositories(ownerAffiliations:OWNER){totalCount}
repositories(ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false,first:100){nodes{name primaryLanguage{name color}}}
contributionsCollection{totalCommitContributions totalIssueContributions totalPullRequestContributions totalPullRequestReviewContributions totalRepositoryContributions contributionCalendar{totalContributions weeks{contributionDays{date contributionCount contributionLevel}}}}}}"""
LEVELS = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def fetch(login):
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        return json.loads(CACHE.read_text())
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json"})
    try:
        user = json.load(urllib.request.urlopen(req))["data"]["user"]
    except Exception as err:  # keep the last good data rather than fail the build
        print(f"GitHub fetch failed ({err}); using {CACHE.name}")
        return json.loads(CACHE.read_text())
    cc = user["contributionsCollection"]
    cal = cc["contributionCalendar"]
    data = {
        "source": "github",
        "calendar": {"total": cal["totalContributions"],
                     "days": [{"date": d["date"], "count": d["contributionCount"], "level": LEVELS[d["contributionLevel"]]}
                              for w in cal["weeks"] for d in w["contributionDays"]]},
        "repos": [{"name": r["name"], "lang": (r["primaryLanguage"] or {}).get("name"),
                   "color": (r["primaryLanguage"] or {}).get("color")} for r in user["repositories"]["nodes"]],
        "totals": {"commits": cc["totalCommitContributions"], "issues": cc["totalIssueContributions"],
                   "prs": cc["totalPullRequestContributions"], "reviews": cc["totalPullRequestReviewContributions"],
                   "repos": user["owned"]["totalCount"]},
    }
    CACHE.write_text(json.dumps(data, indent=0))
    return data


def main():
    p = json.loads((HERE / "profile.json").read_text())
    gh = fetch(p["login"])
    ASSETS.mkdir(exist_ok=True)
    for old in ASSETS.glob("*.svg"):
        old.unlink()
    out = {"hero.svg": hero(p), "card.svg": dev_card(p, gh), "stack.svg": tech(p), "pulse.svg": pulse(gh), "city.svg": city(gh), "footer.svg": footer()}
    rows = max(len(card_lines(pr)) for pr in p["projects"])
    for i, pr in enumerate(p["projects"]):
        out[f"project-{pr['slug']}.svg"] = project(pr, rows, i * 1.7, (0, 10) if i % 2 == 0 else (10, 0))
    for link, pad in zip(p["links"], [(0, 12), (6, 6), (12, 0)]):
        out[f"btn-{link['slug']}.svg"] = button(link, pad)
    for f, s in out.items():
        (ASSETS / f).write_text(s)
    print(f"wrote {len(out)} files, {sum(len(s) for s in out.values()) // 1024} KB")


if __name__ == "__main__":
    main()
