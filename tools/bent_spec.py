"""bent_spec.py - Braidz's BENT page: what goes on the board (drawn by tools/bent_board.py, the family's shared board; this file
only says what is on this plugin's board).

The board is the pedal's workings: a chip for each strand, the pitch tracker that steers them, and the three output traces,
woven over and under each other on their way below the delay daughterboard. The bends (planned, no engine yet):
  SAG      a pot in the Body chip's supply                      -> the pulse droops
  FRAY     a diode across the Edge chip                         -> its peaks fold
  SMEAR    a capacitor over the Space chip's taps               -> the taps blur into each other
  SLIP     a slower capacitor on the pitch tracker              -> the synth voices arrive late
  SWAP     a resistor from the left output to the right one     -> the sides cross
  DUST     the lowest bits of the delay memory lifted           -> the tail turns to grit
  BUS      CLEAN / SERIES / SPLIT: the jumper that joins the three strands
  BEND     the toggle that switches all of it in (down = the stock pedal)
Graphite (near black) solder mask, a plaited loaf in the copper: three strands, one bread. REV GC-150.

Q-Links in COLUMNS (the house direction): the shared bent_board.py draws two rows of four panels, so this file registers a
two-column layout at run time (as other plugins of the family do); bent_board.py stays byte-identical.
"""
import math

from PIL import Image

import bent_board as bb
import strands

bb.MASKS["graphite"] = dict(sub=(17, 17, 18), pour=(52, 52, 53), hi=(68, 68, 69), hi2=(104, 103, 102), hatch=(96, 95, 94),
                            panel=(13, 13, 14), line=(226, 224, 220), dim=(208, 206, 202), edge=(9, 9, 10), bevel=(116, 115, 113))

_mascot = bb.mascot_mask


def _mascot_mask(kind, x, y, s=1.0):
    """A plaited loaf (x, y = its middle): three fat strands, thick in the middle, pinched at both ends."""
    if kind != "loaf":
        return _mascot(kind, x, y, s)
    n, half_len, ph = 260, 128 * s, (-math.pi / 3, math.pi, math.pi / 3)
    pts, half, dep = [[], [], []], [], []
    for i in range(n + 1):
        u = i / n
        fat = math.sin(math.pi * (.07 + .86 * u)) ** .62
        th = 2 * math.pi * 1.72 * u + .5
        half.append(15.5 * s * fat)
        dep.append([math.sin(2 * (th + p)) for p in ph])
        for k, p in enumerate(ph):
            pts[k].append((x - half_len + 2 * half_len * u, y + 30 * s * fat * math.sin(th + p)))
    cross = []
    for a, b in ((0, 1), (0, 2), (1, 2)):
        for i in range(1, n + 1):
            if (pts[a][i - 1][1] - pts[b][i - 1][1]) * (pts[a][i][1] - pts[b][i][1]) < 0:
                o, w = (a, b) if dep[i][a] > dep[i][b] else (b, a)
                cross.append((o, w, pts[a][i][0], pts[a][i][1], half[i] * 2.4 + 4))
    w = strands.Weave([dict(pts=pts[k], half=half, tint=(255, 255, 255)) for k in range(3)], cross, (0, 0, bb.W, bb.H), bb.K, 2.6)
    return w.mask(), [], []


bb.mascot_mask = _mascot_mask

# ---- the two-column layout --------------------------------------------------------------------------------------
COL_X = (40, 962)                 # left / right column of panels
ROW_Y = (44, 186, 328, 470)       # the four panels of a column, top to bottom


def _slot_box(row, col):
    """row 0 = the left column (spec "top"), row 1 = the right column (spec "bottom"); col = place, top to bottom."""
    return COL_X[row], ROW_Y[col], bb.SLOT_W, bb.SLOT_H


def _qlink_rects():
    return ["%d %d %d %d" % (x - 6, ROW_Y[0] - 6, bb.SLOT_W + 12, ROW_Y[3] + bb.SLOT_H - ROW_Y[0] + 12) for x in COL_X]


_layout = bb.control_layout


def _control_layout(ctl, row, col):
    out = _layout(ctl, row, col)
    for wd in out:
        if wd["kind"] == "bseg":                                  # the shared board's 40 px segments: finger size
            wd.update(y=wd["y"] - 4, h=48)
    return out


bb.control_layout = _control_layout
bb.slot_box = _slot_box
bb.qlink_rects = _qlink_rects
bb.SLOT_X = list(COL_X)


def qlink_columns(spec):
    return [[c["param"] for c in spec["top"]], [c["param"] for c in spec["bottom"]]]


LPAD = bb.SLOT_W + 14
RPAD = -14


def lpad(k):
    return (COL_X[0] + LPAD, ROW_Y[k] + bb.SLOT_H + 14)


def rpad(k):
    return (COL_X[1] + RPAD, ROW_Y[k] - 14)


# ---- the parts ----------------------------------------------------------------------------------------------------
CHIP_X, CHIP_Y = 466, (104, 214, 324)
TRACK = (466, 446)
DAUGHTER = (758, 132, 128, 164)                          # x, y, w, h
METALS = ((226, 184, 100), (206, 210, 214), (206, 122, 84))      # gold, tin, copper: one per strand


def weave(lyr):
    """The three output traces: from the chips, plaited, and under the daughterboard as three parallel lines."""
    st, cross, _ = strands.plait(list(CHIP_Y), 532, 582, 742, 800, 214, (32, 15), (6.5, 5.0), 1.5, cord_gap=6)
    for s, y, col in zip(st, CHIP_Y, METALS):
        s["pts"] = [(516 + k, y) for k in range(0, 16, 2)] + s["pts"]
        s["half"] = [6.5] * 8 + s["half"]
        s["tint"] = col
    w = strands.Weave(st, cross, (500, 60, 830, 380), bb.K, 2.4)
    lyr.alpha_composite(w.ink(), (500 * bb.K, 60 * bb.K))


def parts(d, lyr):
    weave(lyr)
    for y, t in zip(CHIP_Y, ("BODY", "EDGE", "SPACE")):
        bb.dip(d, CHIP_X, y, 8, 100, 42, (t,), socket=False, print_size=15)
    bb.dip(d, *TRACK, 8, 100, 42, ("TRACKER",), socket=False, print_size=14)
    x, y, w, h = DAUGHTER
    d.rounded_rectangle([bb.P(x), bb.P(y), bb.P(x + w), bb.P(y + h)], radius=bb.P(7), fill=(24, 58, 54), outline=(120, 168, 156), width=bb.PW(1.4))
    for k in range(9):                                       # its header pins
        px = x + 16 + 12 * k
        for yy in (y + 12, y + h - 12):
            d.ellipse([bb.P(px - 3.4), bb.P(yy - 3.4), bb.P(px + 3.4), bb.P(yy + 3.4)], fill=(222, 184, 102), outline=(90, 66, 30), width=bb.PW(1))
    bb.dip(d, x + w / 2, y + h / 2, 8, 92, 44, ("DELAY", "64K"), socket=False, print_size=14)
    bb.film_box(d, 386, 330, 50, 24, "4n7")
    bb.resistor(d, 764, 864, 76)
    bb.silk_text(d, (792, 90), "L to R", 13)


SPEC = dict(
    mask="graphite",
    title="BRAIDZ",
    rev="REV GC-150",
    mascot=("loaf", 716, 470, 1.0),
    seed=150,
    top=[
        dict(kind="knob", param="Sag", name="Sag", pad_dx=LPAD, to=(428, 138), path=[lpad(0), (396, lpad(0)[1]), (428, 138)]),
        dict(kind="knob", param="Fray", name="Fray", pad_dx=LPAD, to=(428, 248), path=[lpad(1), (366, lpad(1)[1]), (428, 250), (428, 248)]),
        dict(kind="knob", param="Smear", name="Smear", pad_dx=LPAD, to=(386, 342), path=[lpad(2), (356, lpad(2)[1]), (386, 424), (386, 342)]),
        dict(kind="knob", param="Slip", name="Slip", pad_dx=LPAD, to=(428, 480), path=[lpad(3), (352, lpad(3)[1]), (428, 520), (428, 480)]),
    ],
    bottom=[
        dict(kind="knob", param="Swap", name="Swap", pad_dx=RPAD, to=(864, 76), path=[rpad(0), (910, rpad(0)[1]), (864, 76)]),
        dict(kind="knob", param="Dust", name="Dust", pad_dx=RPAD, to=(886, 200), path=[rpad(1), (914, rpad(1)[1]), (886, 200)]),
        dict(kind="seg", param="Bus", name="Bus", options=["CLEAN", "SERIES", "SPLIT"]),
        dict(kind="toggle", param="Bend", name="BEND"),
    ],
    traces=[
        [(504, 138), (504, 180)], [(504, 248), (504, 290)], [(504, 358), (504, 412)],
        [(411, 330), (428, 330)],
        [(764, 76), (774, 86), (774, 134)],
    ],
    parts=parts,
    tape=[],
    wires=[((479, 358), (560, 404), (744, 420), (786, 286), (236, 236, 236))],
    leads=[],
    glue=[(787, 285, 14, 10)],
    kapton=[],
    notes=[
        (348, 98, "droops", 20, -3),
        (346, 236, "frays", 20, -3),
        (398, 376, "blurs", 19, -3),
        (534, 442, "late", 20, -3),
        (664, 60, "they cross", 19, -3),
        (814, 310, "gritty tail", 19, 2),
    ],
    arrows=[],
    skulls=[(350, 52, 10)],
    stars=[(930, 420)],
    tag=(868, 470),
    legend=(470, 562),
)

PRODUCT = "Braidz"
TABS = ["PEDAL", "SHAPE", "BENT"]
ACTIVE = 2
DEMO = {"Sag": (0.35, "35 %"), "Fray": (0.2, "20 %"), "Smear": (0.5, "50 %"), "Slip": (0.0, "0 %"),
        "Swap": (0.4, "40 %"), "Dust": (0.25, "25 %"), "Bus": (1, ""), "Bend": (1, "")}
