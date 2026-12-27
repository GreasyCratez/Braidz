"""lcd.py - the pedal's display: a grey-black dot screen, 2 px to the dot, in one blue-violet ink. It shows the plait (three strands in
three strengths of the ink), the three paths and each path's live recipe. Everything is drawn here, dot by dot; no font file.
MIT, (c) 2026 GreasyCratez."""
import math

from PIL import Image

DOT = 2
COLS, ROWS = 124, 54
CELL = 41                             # dots per path
PAPER, INK = (36, 35, 41), (150, 160, 242)
STRANDS = ((186, 194, 255), (140, 150, 236), (96, 106, 192))
HEAD_Y, NAME_Y = 30, 42

FONT = {                              # 5 x 7
    "A": "01110 10001 10001 11111 10001 10001 10001", "B": "11110 10001 10001 11110 10001 10001 11110", "C": "01111 10000 10000 10000 10000 10000 01111",
    "D": "11110 10001 10001 10001 10001 10001 11110", "E": "11111 10000 10000 11110 10000 10000 11111", "F": "11111 10000 10000 11110 10000 10000 10000",
    "G": "01111 10000 10000 10011 10001 10001 01111", "H": "10001 10001 10001 11111 10001 10001 10001", "I": "111 010 010 010 010 010 111",
    "K": "10001 10010 10100 11000 10100 10010 10001", "L": "10000 10000 10000 10000 10000 10000 11111", "M": "10001 11011 10101 10101 10001 10001 10001",
    "N": "10001 11001 11001 10101 10011 10011 10001", "O": "01110 10001 10001 10001 10001 10001 01110", "P": "11110 10001 10001 11110 10000 10000 10000",
    "R": "11110 10001 10001 11110 10100 10010 10001", "S": "01111 10000 10000 01110 00001 00001 11110", "T": "11111 00100 00100 00100 00100 00100 00100",
    "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100", "W": "10001 10001 10001 10101 10101 11011 10001",
    "Y": "10001 10001 01010 00100 00100 00100 00100", " ": "0 0 0 0 0 0 0"}


def _dots(word, tall=False):
    """The word as a set of dots and its width. tall: 9 rows high, for the live recipe."""
    out, x = set(), 0
    for c in word:
        rows = FONT[c].split()
        if tall:
            rows = rows[:2] + rows[1:2] + rows[2:5] + rows[5:6] + rows[5:]
        out |= {(x + i, y) for y, r in enumerate(rows) for i, b in enumerate(r) if b == "1"}
        x += len(rows[0]) + 1
    return out, x - 1


def _put(px, dots, x, y, ink):
    """One dot = 2 x 2 px, its right and lower edges a shade weaker: the grid of the screen."""
    weak = tuple(int(a * .78 + b * .22) for a, b in zip(ink, PAPER))
    for i, j in dots:
        for u in range(DOT):
            for v in range(DOT):
                px[(x + i) * DOT + u, (y + j) * DOT + v] = (weak if u and v else ink) + (255,)


def _plait():
    """The three strands come in side by side, plait, and leave as one cord: {dot: strand}, None = the dark line of a crossing."""
    n, best = COLS - 8, {}
    for i in range(n):
        u = i / (n - 1)
        run = max(0.0, min(1.0, (u - .10) / .12))
        th = 2 * math.pi * 3.0 * (u - .16)
        amp = 7.6 - 3.4 * max(0.0, (u - .55) / .45)
        half = 2.6 - .9 * max(0.0, (u - .55) / .45)
        for k in range(3):
            ph = th + (k - 1) * 2 * math.pi / 3
            y0, y = (k - 1) * 7.6, amp * math.sin(ph)
            y = y0 * (1 - run) + y * run
            dep = math.sin(2 * ph) * run
            slope = 1 + .28 * abs(math.cos(ph)) * run
            for j in range(-13, 14):
                d = abs(j - y) / slope
                if d <= half + 1.0:
                    best.setdefault((i + 4, j + 14), []).append((dep, k if d <= half else None))
    return {p: max(v, key=lambda q: q[0])[1] for p, v in best.items()}


def background():
    """The fixed picture: paper and plait, RGBA, COLS * DOT x ROWS * DOT px."""
    im = Image.new("RGBA", (COLS * DOT, ROWS * DOT), PAPER + (255,))
    px = im.load()
    for (i, j), k in _plait().items():
        if k is not None and 0 <= i < COLS and 0 <= j < ROWS:
            _put(px, {(0, 0)}, i, j, STRANDS[k])
    return im


def head_strip(letter, name):
    """Two frames, CELL dots wide: the path's name plain, and reversed out of a lit bar while the path is locked."""
    word = letter + " " + name
    dots, w = _dots(word)
    H = 11
    strip = Image.new("RGBA", (CELL * DOT, H * DOT * 2), (0, 0, 0, 0))
    px, x = strip.load(), (CELL - w) // 2
    _put(px, dots, x, 2, INK)
    bar = {(i, j) for i in range(CELL - 1) for j in range(H)}
    _put(px, bar, 0, H, INK)
    _put(px, dots, x, H + 2, PAPER)
    return strip


def name_strip(names):
    """One frame per recipe, its name in tall dots."""
    H = 9
    strip = Image.new("RGBA", (CELL * DOT, H * DOT * len(names)), (0, 0, 0, 0))
    px = strip.load()
    for k, n in enumerate(names):
        dots, w = _dots(n.upper(), True)
        _put(px, dots, (CELL - w) // 2, k * H, INK)
    return strip
