"""Braidz's two baked pages as stomp3d scenes, in flat page positions: a wide desk unit of folded blue steel, its lower step covered
by a brushed steel plate with four footswitches, and its deck in the same blue on the butcher-block desk (PEDAL), and one wide
blue panel (SHAPE). make_skin.py --scene exports them, tools/stomp3d/bake.py bakes them into tools/chassis/ and
tools/chassis_shape/. MIT, (c) 2026 GreasyCratez.
"""
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "stomp3d"))
import stomp3d  # noqa: E402
import gc_mark  # noqa: E402
import skin  # noqa: E402
import wordmark  # noqa: E402

SEMI = os.path.join(HERE, "fonts", "BarlowSemiCondensed-SemiBold.ttf")
K = stomp3d.K

BLUE, DEEP = (0, 99, 166), (0, 50, 104)            # the enamel; its print on a light plate
PALE, INK, GLASS = (240, 245, 250), (10, 14, 44), (9, 9, 11)
LABEL = (208, 221, 234)                            # the light plates
RULE = (74, 150, 210)
STEEL = (176, 179, 184)
KEY = (17, 17, 19)
LIT = (150, 164, 255)                              # the one accent: blue light
LAMP, LAMP_OFF = (74, 84, 255), (22, 24, 66)

# ---- the pedal -------------------------------------------------------------------------------------------------------
BACK = (16, 56, 712, 326)                          # the upper panel
STEP = (12, 368, 720, 212)                         # the lower step, a little wider
PLATE = (25, 399, 694, 168)                        # the steel on it
JACKS = (193, 373, 419, 465, 509, 553, 630, 673)
KNOB = 56
LEVEL, MIX = (94, 158), (652, 158)
KEY_W, KEY_H = 54, 30
KEYS_Y = (130, 186, 242)
KEYS_X = (172, 562)
PAIR = ((617, 687), 242)
KEY_DY = 26                                        # from a key up to its word
BEZEL = (372, 176, 288, 160)                       # the black glass: centre, size
SCREEN = (248, 122, 248, 108)                      # the display in it: top left, size (124 x 54 dots of 2 px)
ROW_X, ROW_Y, ROW_DY = (248, 331, 414, 497), 304, 42
MARK = (122, 313, 118)
WORD = (548, 276)
FOOT_X, FOOT_Y, FOOT_D = (99, 282, 465, 648), 516, 64
LAMP_Y, FOOT_LABEL = 453, 423

# ---- the deck --------------------------------------------------------------------------------------------------------
DECK = (752, 22, 516, 584)
COL_X = (823, 948, 1073, 1198)
HEAD_Y = 54
D_KNOB, D_KNOB_Y = 58, (121, 254)
NAME_DY, WIN_DY, WIN_W, WIN_H = 45, 71, 96, 27
REC_Y, REC_KEYS, REC_DX = 366, (400, 452), 30.5
REC_W, REC_H = 58, 46
LOCK_Y, LOCK_W, LOCK_H = 536, 116, 50

# ---- the SHAPE panel -------------------------------------------------------------------------------------------------
PANEL = (14, 11, 1252, 606)
SCOL_X, SCOL_W = (187, 489, 791, 1093), 280
SROW_Y = (152, 272, 392, 512)
S_KNOB = 76
S_WIN_W, S_WIN_H = 116, 30

CAMERA = dict(zoom=.968, sy=-.010)
ENAMEL = dict(rough=.38, coat=.08, spec=.15, bump=.03, flake=1, flake_scale=260, flake_amount=.16)


def styles():
    smoke = dict(shape="domed", skirt=(116, 113, 112), cap_color=(128, 122, 119), metal=1.0, rough=.22, flutes=11, depth=.12)
    return {"face": dict(smoke, height=.32), "deck": dict(smoke, height=.26), "shape": dict(smoke, height=.36)}


def plate_word(pr, x, y, s, size, w, h):
    """A word in blue on a light plate, as over the pedal's BLENDER key."""
    pr.d.rounded_rectangle([x - w / 2, y - h / 2, x + w / 2, y + h / 2], radius=3.5, fill=LABEL + (255,))
    pr.text((x, y), s, SEMI, size, DEEP, track=1.0, bold=.2)


def logo(pr, x, y, word, cap, track_to=None, **kw):
    """A line of our own capitals, cap top left at (x, y); track_to = the width it must fill."""
    wide = 128.0
    if track_to:
        n = sum(c not in wordmark.NARROW for c in word)
        wide += (track_to - wordmark.width(word, cap)) / n * wordmark.H / cap
    pr.paste(wordmark.art(word, cap, PALE, K, wide, **kw), x, y)
    w = wordmark.width(word, cap, wide)
    pr.note("name " + word, (x, y, x + w, y + cap), None, PALE)


def pedal(sc):
    pr, d = sc.print, sc.print.d
    # the two pots with a word over each, dots at both ends of their travel
    for (x, y), a, b in ((LEVEL, "OUTPUT", "LEVEL"), (MIX, "MIX", "DRY / WET")):
        pr.text((x, y - 67), a, SEMI, 18, PALE, track=.9, bold=.2)
        pr.text((x, y - 49), b, SEMI, 18 if a == "OUTPUT" else 17, PALE, track=.9 if a == "OUTPUT" else .5, bold=.2)
        for sg in (-1, 1):
            d.ellipse([x + sg * 19 - 2.6, y + 36 - 2.6, x + sg * 19 + 2.6, y + 36 + 2.6], fill=PALE + (255,))
    # the black keys
    for y, t in zip(KEYS_Y, ("UNDO", "BLENDER", "BEND")):
        if t == "BLENDER":
            plate_word(pr, KEYS_X[0], y - KEY_DY - .8, t, 17.5, 76, 19)
        else:
            pr.text((KEYS_X[0], y - KEY_DY), t, SEMI, 17.5, PALE, track=.9, bold=.2)
    for x, y, t in ((KEYS_X[1], KEYS_Y[0], "LOCK A"), (KEYS_X[1], KEYS_Y[1], "LOCK B"), (PAIR[0][0], PAIR[1], "LOCK C"), (PAIR[0][1], PAIR[1], "ON/OFF")):
        pr.text((x, y - KEY_DY), t, SEMI, 17.5, PALE, track=.7, bold=.2)
    # the screen: a slab of black glass; make_skin.py lays the display on it, dot by dot
    x, y, w, h = BEZEL
    sc.j["windows"].append(dict(x=x, y=y, w=w, h=h, color=GLASS, slab="back", rim=(0, 40, 86), radius=3))
    # the row under it
    for x, t in zip(ROW_X, ("BODY", "EDGE", "SPACE", "TIME")):
        pr.text((x, ROW_Y + ROW_DY), t, SEMI, 18, PALE, track=1.2, bold=.2)
    pr.mark(gc_mark, *MARK, PALE)
    x, y = WORD
    logo(pr, x, y, "THREE-PATH", 12.2)
    logo(pr, x, y + 18, "SYNTHESIZER", 12.2, 164)
    logo(pr, x, y + 38, "BRAIDZ", 24, 164, slits=True)
    # a soft contact shadow under every footswitch
    with pr.layer(opacity=.62, blur=3.6) as g:
        for fx in FOOT_X:
            r = FOOT_D / 2 + 3
            g.ellipse([fx + 2.5 - r, FOOT_Y + 2.5 - r, fx + 2.5 + r, FOOT_Y + 2.5 + r], fill=(12, 13, 16, 255))
    # the fold: the two lines of light along its bends
    with pr.layer(opacity=.42, blur=.7) as g:
        g.line([(BACK[0] + 7, BACK[1] + BACK[3] - 10), (BACK[0] + BACK[2] - 7, BACK[1] + BACK[3] - 10)], fill=(150, 208, 244, 255), width=2.2, caps=False)
        g.line([(STEP[0] + 7, PLATE[1] - 5.5), (STEP[0] + STEP[2] - 7, PLATE[1] - 5.5)], fill=(150, 208, 244, 255), width=2.0, caps=False)
    # the steel: its brushed grain, then the words
    x, y, w, h = PLATE
    rnd = random.Random(150)
    for tone, op in (((52, 55, 60), .15), ((240, 243, 248), .16)):
        with pr.layer(opacity=op) as g:
            for _ in range(330):
                a, n, yy = x + rnd.uniform(-60, w), rnd.uniform(60, 420), y + rnd.uniform(1, h - 1)
                g.line([(max(x + 1, a), yy), (min(x + w - 1, a + n), yy)], fill=tone + (rnd.randint(60, 255),), width=rnd.choice((.25, .25, .5)), caps=False)
    for fx, t in zip(FOOT_X, ("ACTIVE", "BEND", "UNDO", "BLENDER")):
        pr.text((fx, FOOT_LABEL), t, SEMI, 19.5, INK, track=.9, bold=.35)


def deck(sc, widgets):
    pr, d = sc.print, sc.print.d
    for i, (x, n) in enumerate(zip(COL_X, ("MASTER", "BODY", "EDGE", "SPACE"))):
        plate_word(pr, x, HEAD_Y, n, 19, 108, 25)
        if i:
            xx = x - (COL_X[1] - COL_X[0]) / 2
            d.line([(xx, HEAD_Y - 12), (xx, LOCK_Y + 25)], fill=RULE + (255,), width=1.3)
    for w in widgets:
        if w.get("label"):
            pr.text((w["lx"], w["ly"]), w["label"], SEMI, w.get("ls", 18.5), PALE, track=1.2, bold=.2)


def build(widgets):
    px, py, pw, ph = PLATE
    screws = [[a, b] for a in (px + 16, px + pw / 2, px + pw - 16) for b in (py + 16, py + ph - 16)]
    fold = dict(color=BLUE, flake_color=(40, 140, 214), finish="satin", finish_opts=ENAMEL, ink_glow=.10, radius=6)
    sc = stomp3d.Scene(
        slabs=[dict(id="steel", rect=list(PLATE), height=.53, radius=3, color=STEEL, finish="brushed", finish_opts=dict(rough=.40, bump=.22), bevel=.008, ink_glow=.12,
                    screws=screws, screw=dict(r=7.5, hex=True)),
               dict(fold, id="back", rect=list(BACK), height=.76, bevel=.08, top_jacks=list(JACKS)),
               dict(fold, id="step", rect=list(STEP), height=.50, bevel=.05),
               dict(fold, id="deck", rect=list(DECK), height=.40, bevel=.05, radius=8)],
        styles=styles(), camera=CAMERA)
    pedal(sc)
    deck(sc, widgets)
    skin.scene(sc, widgets, SEMI, window=GLASS, rim=(0, 40, 86), key=KEY)
    return sc


def build_shape(widgets):
    sc = stomp3d.Scene(slabs=[dict(id="deck", rect=list(PANEL), height=.42, radius=8, color=BLUE, flake_color=(40, 140, 214), finish="satin", finish_opts=ENAMEL, ink_glow=.10, bevel=.05)],
                       styles=styles(), camera=CAMERA)
    pr, d = sc.print, sc.print.d
    for i, (x, n) in enumerate(zip(SCOL_X, ("INPUT", "BODY", "EDGE", "SPACE"))):
        plate_word(pr, x, 62, n, 21, 256, 27)
        if i:
            d.line([(x - 151, 49), (x - 151, 578)], fill=RULE + (255,), width=1.5)
    for w in widgets:
        if w.get("label"):
            pr.text((w["lx"], w["ly"]), w["label"], SEMI, w.get("ls", 21), PALE, track=1.5, bold=.2)
    skin.scene(sc, widgets, SEMI, window=GLASS, rim=(0, 40, 86), key=KEY)
    return sc
