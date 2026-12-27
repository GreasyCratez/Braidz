"""wordmark.py - Braidz's own extended techno capitals, drawn from plain polygons: square letters with 45 degree corners. In the big
name every letter is cut once where one of its strokes passes over another, like the strands of a plait. No font file.
MIT, (c) 2026 GreasyCratez."""
from PIL import Image, ImageDraw

H = 100.0
GAP = 17.0                            # between letters, in letter units
SS = 4
NARROW = {"I": 32.0, "-": 62.0, " ": 40.0}


def _box(x0, y0, x1, y1, tl=0, tr=0, br=0, bl=0):
    """A rectangle with its corners cut off at 45 degrees."""
    return [(x0 + tl, y0), (x1 - tr, y0), (x1, y0 + tr), (x1, y1 - br), (x1 - br, y1), (x0 + bl, y1), (x0, y1 - bl), (x0, y0 + tl)]


def _glyph(c, w, v, h):
    """(filled polygons, polygons cut out again, the slits of the big name) for a letter w wide: v, h = upright and level strokes."""
    m = (H - 3 * h) / 2                                   # the height of one of two counters
    r = w - v
    y1, y2 = h + m, 2 * h + m                             # the middle bar
    if c == "B":
        return [_box(0, 0, w, H, 0, 20, 20, 0)], [_box(v, h, r, y1, 0, 5, 5, 0), _box(v, y2, r, H - h, 0, 5, 5, 0), [(w + 1, 39), (w - 10, 50), (w + 1, 61)]], [[(-1, 60), (v, 48), (v, 55), (-1, 67)]]
    if c in "RP":
        pos, neg = [_box(0, 0, w, 66, 0, 20, 20, 0), _box(0, 50, v, H)], [_box(v, h, r, 66 - h, 0, 5, 5, 0)]
        if c == "R":
            pos.append([(w * .42, 60), (w * .42 + v * 1.25, 60), (w + 5, H), (w + 5 - v * 1.28, H)])
        return pos, neg, [[(v - 1, 66), (w, 66), (w, 73), (v - 1, 73)]]
    if c == "A":
        return [_box(0, 0, w, H, 30, 30)], [_box(v, h, r, 49, 9, 9), _box(v, 49 + h, r, H + 1)], [[(r - 1, 41), (w + 1, 53), (w + 1, 60), (r - 1, 48)]]
    if c == "I":
        return [_box(0, 0, NARROW["I"], H)], [], [[(-1, 58), (33, 46), (33, 53), (-1, 65)]]
    if c == "D":
        return [_box(0, 0, w, H, 0, 27, 27, 0)], [_box(v, h, r, H - h, 0, 13, 13, 0)], [[(-1, 47), (v + 1, 35), (v + 1, 42), (-1, 54)]]
    if c == "Z":
        k = h * 1.35
        return [[(0, 0), (w, 0), (w, k), (w * .44, H - h), (w, H - h), (w, H), (0, H), (0, H - k), (w * .56, h), (0, h)]], [], [[(w * .30, 60), (w * .72, 44), (w * .72, 51), (w * .30, 67)]]
    if c == "S":
        return [_box(0, 0, w, H, 18, 0, 18, 0)], [_box(v, h, w + 1, y1), _box(-1, y2, r, H - h)], []
    if c == "E":
        return [_box(0, 0, w, H, 16, 0, 0, 16)], [_box(v, h, w + 1, y1), _box(v, y2, w + 1, H - h)], []
    if c == "T":
        return [_box(0, 0, w, h), _box((w - v) / 2, 0, (w + v) / 2, H)], [], []
    if c == "H":
        return [_box(0, 0, w, H)], [_box(v, -1, r, 50 - h / 2), _box(v, 50 + h / 2, r, H + 1)], []
    if c == "N":
        return [_box(0, 0, v, H), _box(r, 0, w, H), [(0, 0), (v * 1.1, 0), (w, H), (w - v * 1.1, H)]], [], []
    if c == "Y":
        return [[(0, 0), (v * 1.15, 0), (w / 2, 38), (w - v * 1.15, 0), (w, 0), ((w + v) / 2, 62), ((w + v) / 2, H), ((w - v) / 2, H), ((w - v) / 2, 62)]], [], []
    if c == "-":
        return [_box(6, 50 - h / 2, NARROW["-"] - 6, 50 + h / 2)], [], []
    return [], [], []


def width(word, cap, wide=128.0):
    return cap / H * (sum(NARROW.get(c, wide) for c in word) + GAP * (len(word) - 1))


def art(word, cap, fill, k=4, wide=128.0, v=33.0, h=23.0, slits=False):
    """The word cap px high as an RGBA picture at k x its size, its cap top at the picture's top."""
    s = cap / H * k * SS
    mask = Image.new("L", (int(width(word, cap, wide) * k * SS + 8 * s), int(H * s + SS)), 0)
    d, x = ImageDraw.Draw(mask), 0.0
    for c in word:
        w = NARROW.get(c, wide)
        g = Image.new("L", mask.size, 0)
        gd = ImageDraw.Draw(g)
        pos, neg, cut = _glyph(c, w, v, h)
        for polys, on in ((pos, 255), (neg, 0), (cut if slits else (), 0)):
            for p in polys:
                gd.polygon([((x + a) * s, b * s) for a, b in p], fill=on)
        d.bitmap((0, 0), g, fill=255)
        x += w + GAP
    mask = mask.resize((mask.width // SS, mask.height // SS), Image.LANCZOS)
    im = Image.new("RGBA", mask.size, tuple(fill) + (255,))
    im.putalpha(mask)
    return im


if __name__ == "__main__":
    import sys
    im = Image.new("RGB", (900, 330), (0, 104, 176))
    for word, cap, y, sl in (("BRAIDZ", 22, 180, True), ("THREE-PATH", 12, 20, False), ("SYNTHESIZER", 12, 90, False)):
        a = art(word, cap, (236, 242, 248), slits=sl)
        im.paste(a, (30, y), a)
    im.save(sys.argv[1])
