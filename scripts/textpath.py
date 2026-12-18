"""Turn text into SVG path outlines with HarfBuzz.

GitHub serves README images under a strict content policy, so web fonts
inside an SVG are not guaranteed to load. Every word in these images is
shaped by HarfBuzz and written out as vector outlines instead. Each glyph
is defined once per SVG and reused, which keeps the files small.
"""
from pathlib import Path

import uharfbuzz as hb

FONT_DIR = Path(__file__).parent / "fonts"


class _Pen:
    """Collects outline commands for one glyph, offset to its pen position."""

    def __init__(self, dx, dy):
        self.dx, self.dy, self.parts = dx, dy, []

    def _p(self, pt):
        return f"{round(pt[0] + self.dx)} {round(pt[1] + self.dy)}"

    def moveTo(self, p):
        self.parts.append("M" + self._p(p))

    def lineTo(self, p):
        self.parts.append("L" + self._p(p))

    def curveTo(self, c1, c2, p):
        self.parts.append("C" + " ".join(self._p(x) for x in (c1, c2, p)))

    def qCurveTo(self, c, p):
        self.parts.append("Q" + self._p(c) + " " + self._p(p))

    def closePath(self):
        self.parts.append("Z")


class Sheet:
    """Glyph outlines shared by one SVG: each glyph is defined once, then reused."""

    def __init__(self):
        self.defs = {}

    def ref(self, face, gid):
        key = (face.tag, gid)
        if key not in self.defs:
            pen = _Pen(0, 0)
            face.font.draw_glyph_with_pen(gid, pen)
            self.defs[key] = "".join(pen.parts)
        return f"{face.tag}{gid}" if self.defs[key] else None

    def flush(self):
        out = "".join(f'<path id="{t}{g}" d="{d}"/>' for (t, g), d in self.defs.items() if d)
        self.defs = {}
        return out


SHEET = Sheet()


class Typeface:
    _faces = {}
    _count = 0

    def __init__(self, file, weight=400, features=None, **axes):
        if file not in self._faces:
            self._faces[file] = hb.Face(hb.Blob.from_file_path(str(FONT_DIR / file)))
        self.face = self._faces[file]
        self.upem = self.face.upem
        self.font = hb.Font(self.face)
        self.font.set_variations({"wght": weight, **axes})
        self.features = {"kern": True, "liga": True, **(features or {})}
        self.tag = "abcdefghijklmnopqrstuvwxyz"[Typeface._count]
        Typeface._count += 1

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.font, buf, self.features)
        return buf.glyph_infos, buf.glyph_positions

    def measure(self, text, size, tracking=0):
        """Advance width in px. tracking is in thousandths of an em."""
        if not text:
            return 0.0
        infos, pos = self.shape(text)
        units = sum(p.x_advance for p in pos) + tracking * self.upem / 1000 * max(len(infos) - 1, 0)
        return units * size / self.upem

    def place(self, text, x, y, size, fill, anchor="start", tracking=0):
        """Return (svg group, width in px). y is the baseline."""
        infos, pos = self.shape(text)
        track = tracking * self.upem / 1000
        width_u = sum(p.x_advance for p in pos) + track * max(len(infos) - 1, 0)
        k = size / self.upem
        if anchor == "middle":
            x -= width_u * k / 2
        elif anchor == "end":
            x -= width_u * k
        pen_x, uses = 0, []
        for info, p in zip(infos, pos):
            ref = SHEET.ref(self, info.codepoint)
            if ref:
                gx, gy = round(pen_x + p.x_offset), round(p.y_offset)
                uses.append(f'<use href="#{ref}" x="{gx}"' + (f' y="{gy}"' if gy else "") + "/>")
            pen_x += p.x_advance + track
        group = (f'<g transform="translate({x:.1f} {y:.1f}) scale({k:.5f} {-k:.5f})" '
                 f'fill="{fill}">{"".join(uses)}</g>')
        return group, width_u * k

    def wrap(self, text, size, max_width):
        lines, line = [], ""
        for word in text.split():
            trial = f"{line} {word}".strip()
            if line and self.measure(trial, size) > max_width:
                lines.append(line)
                line = word
            else:
                line = trial
        if line:
            lines.append(line)
        return lines


def text(face, s, x, y, size, fill, anchor="start", tracking=0):
    """SVG markup that draws the string s with glyphs from the shared sheet."""
    return face.place(s, x, y, size, fill, anchor, tracking)[0]
