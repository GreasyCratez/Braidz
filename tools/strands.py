"""strands.py - Braidz's own art: flat ribbons that really go over and under each other. One small engine cuts a clean gap into
the lower ribbon at every crossing and shades it there; the plait on the face, the name and the little key icon all use it.
Coordinates are flat page pixels. MIT, (c) 2026 GreasyCratez."""
import math

from PIL import Image, ImageChops, ImageDraw, ImageFilter

TINTS = ((204, 214, 229), (138, 177, 217), (80, 132, 194))          # A Body, B Edge, C Space
NIGHT = (7, 14, 34)


def outline(pts, half):
    """The polygon of a ribbon along pts; half = half its width, a number or one per point. Square ends."""
    n = len(pts)
    left, right = [], []
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        q = math.hypot(dx, dy) or 1
        h = half[i] if isinstance(half, (list, tuple)) else half
        left.append((x - dy / q * h, y + dx / q * h))
        right.append((x + dy / q * h, y - dx / q * h))
    return left + right[::-1]


class Weave:
    """strokes: dict(pts, half, tint[, clip=(y0, y1)]); crossings: (over, under, x, y, radius)."""

    def __init__(self, strokes, crossings, box, k=4, gap=3.0):
        self.s, self.box, self.k = strokes, box, k
        x0, y0, x1, y1 = box
        self.size = (int(round((x1 - x0) * k)), int(round((y1 - y0) * k)))
        self.masks = [self._mask(s) for s in strokes]
        self.shades = [Image.new("L", self.size, 0) for _ in strokes]
        for over, under, x, y, r in crossings:
            spot = Image.new("L", self.size, 0)
            c = [(x - r - x0) * k, (y - r - y0) * k, (x + r - x0) * k, (y + r - y0) * k]
            ImageDraw.Draw(spot).ellipse(c, fill=255)
            cut = ImageChops.multiply(self._mask(strokes[over], gap), spot)
            self.masks[under] = ImageChops.subtract(self.masks[under], cut)
            soft = cut.filter(ImageFilter.GaussianBlur(3.4 * k))
            self.shades[under] = ImageChops.lighter(self.shades[under], soft)

    def _mask(self, s, grow=0.0):
        x0, y0 = self.box[:2]
        k = self.k
        h = s["half"]
        h = [v + grow for v in h] if isinstance(h, (list, tuple)) else h + grow
        m = Image.new("L", self.size, 0)
        ImageDraw.Draw(m).polygon([((x - x0) * k, (y - y0) * k) for x, y in outline(s["pts"], h)], fill=255)
        if s.get("clip") and not grow:
            a, b = ((v - y0) * k for v in s["clip"])
            keep = Image.new("L", self.size, 0)
            ImageDraw.Draw(keep).rectangle([0, a, self.size[0], b - 1], fill=255)
            m = ImageChops.multiply(m, keep)
        return m

    def ink(self):
        im = Image.new("RGBA", self.size, (0, 0, 0, 0))
        for s, m, sh in zip(self.s, self.masks, self.shades):
            col = Image.new("RGB", self.size, s["tint"])
            col.paste(tuple(int(v * .42) for v in s["tint"]), (0, 0), sh.point(lambda v: min(255, int(v * 1.15))))
            lay = col.convert("RGBA")
            lay.putalpha(m)
            im.alpha_composite(lay)
        return im

    def mask(self):
        m = Image.new("L", self.size, 0)
        for q in self.masks:
            m = ImageChops.lighter(m, q)
        return m


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * t * (t * (6 * t - 15) + 10)


def mix(a, b, t):
    return a + (b - a) * t


def soften(pts, reach=26, sigma=9.0):
    """Take the last trace of a corner out of a line that runs left to right; its two ends stay where they are."""
    w = [math.exp(-.5 * (k / sigma) ** 2) for k in range(-reach, reach + 1)]
    ys, n = [p[1] for p in pts], len(pts)
    return [(x, sum(v * ys[min(n - 1, max(0, i + k - reach))] for k, v in enumerate(w)) / sum(w)) for i, (x, _y) in enumerate(pts)]


def plait(starts, xs, x_join, x_cord, x1, cy, amp, half, turns, step=1.0, cord_gap=3.4):
    """Three strands: each leaves at (xs, starts[i]), joins a flat three-strand plait at x_join that tightens and becomes one
    cord of three parallel lines at x_cord, running out to x1. amp, half = (at the join, at the cord). turns = lengths of plait.
    Returns (strokes, crossings, order) ; order = the strand in the cord's lanes, top to bottom."""
    n = int((x1 - xs) / step)
    phases = (-math.pi / 3, math.pi, math.pi / 3)                    # Body on top, Edge in the middle, Space below
    line = [[] for _ in phases]
    halves, depth = [], []
    for i in range(n + 1):
        x = xs + i * step
        u = min(1.0, max(0.0, (x - x_join) / (x_cord - x_join)))
        th = 2 * math.pi * turns * (u ** 1.12) - 1.1 * max(0.0, (x_join - x) / (x_join - xs))
        a, h = mix(amp[0], amp[1], u), mix(half[0], half[1], smooth(u))
        halves.append(h)
        depth.append([math.sin(2 * (th + p)) for p in phases])
        for k, p in enumerate(phases):
            line[k].append((x, a * math.sin(th + p)))
    last = sorted(range(3), key=lambda k: line[k][-1][1])
    pts = [[] for _ in phases]
    for i in range(n + 1):
        x = xs + i * step
        into = smooth((x - xs) / (x_join - xs + 46))
        out = smooth((x - (x_cord - 26)) / 44)
        lane = 2 * half[1] + cord_gap
        for k in range(3):
            y = mix(starts[k], cy + line[k][i][1], into)
            pts[k].append((x, mix(y, cy + (last.index(k) - 1) * lane, out)))
    pts = [soften(p) for p in pts]
    cross = []
    for a, b in ((0, 1), (0, 2), (1, 2)):
        for i in range(1, n + 1):
            p, q = pts[a][i - 1][1] - pts[b][i - 1][1], pts[a][i][1] - pts[b][i][1]
            if p == 0 or p * q < 0:
                o, w = (a, b) if depth[i][a] > depth[i][b] else (b, a)
                cross.append((o, w, pts[a][i][0], pts[a][i][1], halves[i] * 2.3 + 6))
    return [dict(pts=pts[k], half=list(halves), tint=TINTS[k]) for k in range(3)], cross, last


def icon(k, w, h, inks, turns=1.25):
    """A short piece of plait for a key: an RGBA picture of w x h at k times its size."""
    n = 160
    pts, dep = [[], [], []], []
    ph = (-math.pi / 3, math.pi, math.pi / 3)
    half = h * .125
    for i in range(n + 1):
        u = i / n
        th = 2 * math.pi * turns * u
        dep.append([math.sin(2 * (th + p)) for p in ph])
        for j, p in enumerate(ph):
            pts[j].append((-6 + (w + 12) * u, h / 2 + (h / 2 - half - 1.5) * math.sin(th + p)))
    cross = []
    for a, b in ((0, 1), (0, 2), (1, 2)):
        for i in range(1, n + 1):
            if (pts[a][i - 1][1] - pts[b][i - 1][1]) * (pts[a][i][1] - pts[b][i][1]) < 0:
                o, q = (a, b) if dep[i][a] > dep[i][b] else (b, a)
                cross.append((o, q, pts[a][i][0], pts[a][i][1], half * 2.6 + 2))
    v = Weave([dict(pts=pts[j], half=half, tint=inks[j]) for j in range(3)], cross, (0, 0, w, h), k, 1.5)
    v.shades = [Image.new("L", v.size, 0)] * 3
    return v.ink()
