"""Geometry for the star patterns: tilings, girih tiles and Hankin's method.

Hankin's method draws two rays from the midpoint of every edge of a tiling,
tilted into each tile by a contact angle. Where neighbouring rays meet, they
form the stars and rosettes of Islamic geometric art.
"""
import math


def regular(n, r, cx=0.0, cy=0.0, rot=0.0):
    """Vertices of a regular n-gon, counter-clockwise in y-up maths terms."""
    return [(cx + r * math.cos(rot + 2 * math.pi * k / n),
             cy + r * math.sin(rot + 2 * math.pi * k / n)) for k in range(n)]


def turtle(interior_angles, side=1.0):
    """Polygon from its interior angles (degrees), unit edges, CCW."""
    pts, x, y, heading = [], 0.0, 0.0, 0.0
    for a in interior_angles:
        pts.append((x, y))
        x += side * math.cos(heading)
        y += side * math.sin(heading)
        heading += math.radians(180 - a)
    cx = sum(p[0] for p in pts) / len(pts)
    cy = sum(p[1] for p in pts) / len(pts)
    return [(px - cx, py - cy) for px, py in pts]


# The five girih tiles, all with unit edges.
GIRIH = {
    "decagon": [144] * 10,
    "pentagon": [108] * 5,
    "hexagon": [72, 144, 144, 72, 144, 144],
    "rhombus": [72, 108, 72, 108],
    "bowtie": [72, 72, 216, 72, 72, 216],
}


def _rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def _unit(v):
    m = math.hypot(*v)
    return (v[0] / m, v[1] / m)


def _intersect(p, d, q, e):
    """Intersection of lines p + t d and q + s e, or None if parallel."""
    den = d[0] * e[1] - d[1] * e[0]
    if abs(den) < 1e-9:
        return None
    t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return (p[0] + t * d[0], p[1] + t * d[1])


def _ccw(poly):
    area = sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1]
               for i in range(len(poly)))
    return poly if area > 0 else poly[::-1]


def hankin(poly, theta_deg):
    """Star of one tile: alternating midpoint / contact point loop, plus facets.

    Returns (star, facets): star is the closed loop M0 P0 M1 P1 ...; facets
    are the triangles and kites that the star cuts the tile into.
    """
    poly = _ccw(poly)
    n, th = len(poly), math.radians(theta_deg)
    mids = [((poly[i][0] + poly[(i + 1) % n][0]) / 2, (poly[i][1] + poly[(i + 1) % n][1]) / 2)
            for i in range(n)]
    cx = sum(p[0] for p in poly) / n
    cy = sum(p[1] for p in poly) / n
    star, facets = [], []
    for i in range(n):
        j = (i + 1) % n
        v = poly[j]
        fwd = _unit((poly[j][0] - poly[i][0], poly[j][1] - poly[i][1]))
        nxt = _unit((poly[(j + 1) % n][0] - poly[j][0], poly[(j + 1) % n][1] - poly[j][1]))
        p = _intersect(mids[i], _rot(fwd, th), mids[j], _rot((-nxt[0], -nxt[1]), -th))
        edge = math.hypot(poly[j][0] - poly[i][0], poly[j][1] - poly[i][1])
        if p is None or math.hypot(p[0] - v[0], p[1] - v[1]) > 4 * edge:
            p = ((mids[i][0] + mids[j][0]) / 2, (mids[i][1] + mids[j][1]) / 2)
        star += [mids[i], p]
        facets.append([mids[i], v, mids[j], p])
        facets.append([(cx, cy), mids[i], p])
        facets.append([(cx, cy), p, mids[j]])
    return star, facets


def tiling_488(x0, y0, x1, y1, side):
    """Octagons and squares (the 4.8.8 tiling) covering a rectangle."""
    w = side * (1 + math.sqrt(2))
    r_oct = side / (2 * math.sin(math.pi / 8))
    r_sq = side / math.sqrt(2)
    tiles = []
    i0, i1 = math.floor(x0 / w) - 1, math.ceil(x1 / w) + 1
    j0, j1 = math.floor(y0 / w) - 1, math.ceil(y1 / w) + 1
    for i in range(i0, i1 + 1):
        for j in range(j0, j1 + 1):
            tiles.append(("oct", regular(8, r_oct, i * w, j * w, math.pi / 8)))
            tiles.append(("sq", regular(4, r_sq, (i + .5) * w, (j + .5) * w, math.pi / 4)))
    return tiles


def path_d(points, close=True, nd=1):
    s = "M" + "L".join(f"{x:.{nd}f} {y:.{nd}f}" for x, y in points)
    return s + ("Z" if close else "")


def transform(points, scale=1.0, dx=0.0, dy=0.0, rot=0.0):
    out = []
    for x, y in points:
        x, y = _rot((x, y), rot)
        out.append((x * scale + dx, y * scale + dy))
    return out


def lie_flat(points):
    """Rotate a polygon so its bounding box is as short as possible."""
    best = min(range(0, 180), key=lambda a: _height(transform(points, rot=math.radians(a))))
    return math.radians(best)


def _height(points):
    ys = [y for _, y in points]
    return max(ys) - min(ys)


def star8(cx, cy, r, inner=0.7654):
    """Eight-pointed star; inner=0.7654 is the classic two-squares khatam."""
    pts = []
    for k in range(16):
        a = math.pi / 8 * k - math.pi / 2
        rr = r if k % 2 == 0 else r * inner
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts
