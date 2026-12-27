#!/usr/bin/env python3
"""Braidz skin: writes Plugin Skins (TUI.json, Q-Links.json, every PNG) from code, plus screen previews.

  PEDAL    the pedal (six knobs, seven keys, the display, four footswitches) and its deck: four Q-Link columns.
  SHAPE    the envelope and what each strand does: four Q-Link columns.
  BENT     the circuit-bent board (tools/bent_board.py + tools/bent_spec.py), two Q-Link columns.

Usage:  make_skin.py <build/params.json> <out skins dir> [--preview <dir>] [--scene <dir> [--page shape]]
MIT, (c) 2026 GreasyCratez.
"""
import argparse
import json
import os
import shutil
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.environ.get("MPC_SDK") or os.path.join(HERE, "..", "..", ".."), "tools"))
from gen_ui import (Obj, obj, dump_json, entry, component_definition, button_data, knob_overlay_data,  # noqa: E402
                    overlay_component)
import bent_board  # noqa: E402
import bent_spec   # noqa: E402
import face3d as F  # noqa: E402
import lcd         # noqa: E402
import params as T  # noqa: E402
import stomp3d     # noqa: E402
import skin        # noqa: E402
import strands     # noqa: E402

SS = stomp3d.SS
VALUE_COL = (190, 198, 255)
BGC = "ff241812"
R = "%d %d %d %d"
P = T.INDEX
LANES = ("Body", "Edge", "Space")
RECIPES = {"Body": T.BODY, "Edge": T.EDGE, "Space": T.SPACE}

# Q-Link columns, top to bottom: the tables of the design brief
DECK = [["Level", "Mix", "Blend", "Active"], ["Body", "Body Tone", "Body Recipe", "Body Lock"], ["Edge", "Edge Tone", "Edge Recipe", "Edge Lock"],
        ["Space", "Time", "Space Recipe", "Space Lock"]]
SHAPE = [["Attack", "Release", "Gate", "Glide"], ["Body Drive", "Body Cut", "Body Oct", "Body Mode"], ["Edge Drive", "Edge Reso", "Edge Oct", "Edge Mode"],
         ["Send", "Feedback", "Damp", "Route"]]

DEMO = {p["name"]: T.norm(p) for p in T.TABLE}
DEMO_TEXT = {p["name"]: T.text(p) for p in T.TABLE}


def H(name):
    return "Parameter %d" % P[name]


def slug(s):
    return s.lower().replace(" ", "_").replace("+", "p").replace("-", "m")


# ------------------------------------------------------------------------------------------------------------------
# Drawn legends
# ------------------------------------------------------------------------------------------------------------------
def padlock(d, cx, cy, s, ink, shut):
    """A small padlock centred on cx, cy: 13 x 17 units of s."""
    w, h, sh = 13 * s, 9.5 * s, 8 * s
    top = cy - (h + sh) / 2
    lift = 0 if shut else -1.6 * s
    x0, x1 = cx - w * .33, cx + w * .33
    d.arc([x0, top + lift, x1, top + lift + 2 * (x1 - x0) * .62], 180, 360, fill=ink, width=max(1, int(2.1 * s)))
    yy = top + lift + (x1 - x0) * .62
    d.line([(x0 + s, yy), (x0 + s, top + sh + s)], fill=ink, width=max(1, int(2.1 * s)))
    d.line([(x1 - s, yy), (x1 - s, top + sh + s if shut else yy + 1.6 * s)], fill=ink, width=max(1, int(2.1 * s)))
    d.rounded_rectangle([cx - w / 2, top + sh, cx + w / 2, top + sh + h], radius=1.8 * s, fill=ink)


def lock_legend(d, cx, cy, s, on):
    ink = (F.INK if on else F.PALE) + (255,)
    f = ImageFont.truetype(F.SEMI, int(19 * s))
    padlock(d, cx - 28 * s, cy - .5 * s, 1.12 * s, ink, on)
    d.text((cx + 10 * s, cy), "LOCK", font=f, fill=ink, anchor="mm")


def blend_legend(d, cx, cy, s, on):
    """The Blender's key: the plait of the display, and what a press does."""
    art = strands.icon(s, 84, 34, lcd.STRANDS)
    d._image.alpha_composite(art, (int(cx - art.width / 2), int(cy - 34 * s)))
    d.text((cx, cy + 21 * s), "NEXT", font=ImageFont.truetype(F.SEMI, int(20 * s)), fill=F.PALE + (255,), anchor="mm")


# ------------------------------------------------------------------------------------------------------------------
# Layout tables (FLAT page positions; tools/face3d.py builds the 3D scenes from them)
# ------------------------------------------------------------------------------------------------------------------
def key(p, idx, n, cx, cy, w, h, page, lit, **kw):
    img = "key_%s_%s_%d" % (page, slug(p), idx)
    return dict(dict(kind="button", param=p, id="%s %s %d" % (page, p, idx), idx=idx, n=n, cx=cx, cy=cy, w=w, h=h, lit=lit, glow=.50, pure=1.12, pad=3, pad_y=7,
                     radius=8, off=img + "_off.png", on=img + "_on.png", ink=F.PALE, ink_on=F.INK), **kw)


def face_widgets():
    wg = []
    for (x, y), p in zip((F.LEVEL, F.MIX) + tuple((x, F.ROW_Y) for x in F.ROW_X), ("Level", "Mix") + LANES + ("Time",)):
        wg.append(dict(kind="knob", id="face " + p, param=p, cx=x, cy=y, wy=None, size=F.KNOB, style="face"))
    # the black keys: a press key stays dark (its lamp is on the steel), a lock key lights up while it holds its path
    cap = dict(draw=lambda *a: None, radius=4, pad=4, pad_y=22, glow=.62)
    for y, p in zip(F.KEYS_Y, ("Undo", "Blend", "Bend")):
        wg.append(key(p, 1, 1, F.KEYS_X[0], y, F.KEY_W, F.KEY_H, "face", F.LIT, momentary=True, **cap))
    for x, y, p in ((F.KEYS_X[1], F.KEYS_Y[0], "Body Lock"), (F.KEYS_X[1], F.KEYS_Y[1], "Edge Lock"), (F.PAIR[0][0], F.PAIR[1], "Space Lock")):
        wg.append(key(p, 1, 1, x, y, F.KEY_W, F.KEY_H, "face", F.LIT, **cap))
    wg.append(key("Active", 1, 1, F.PAIR[0][1], F.PAIR[1], F.KEY_W, F.KEY_H, "face", F.LIT, momentary=True, **cap))
    for x, p in zip(F.FOOT_X, ("Active", "Bend", "Undo", "Blend")):
        wg.append(dict(kind="led", param=p, cx=x, cy=F.LAMP_Y, r=5.2, tall=2.5, colors=[F.LAMP], off=F.LAMP_OFF, strip="led_%s.png" % p.lower(), frames=2))
        wg.append(dict(kind="stomp", id="steel " + p, param=p, cx=x, cy=F.FOOT_Y, size=F.FOOT_D, hw=dict(cap=(226, 228, 232), cap_metal=1, nut=(112, 114, 119), polished=True, turn=8 + x % 37)))
    # the deck
    for x, col, names in zip(F.COL_X, DECK, (("LEVEL", "MIX"), ("GAIN", "TONE"), ("GAIN", "TONE"), ("GAIN", "TIME"))):
        for y, p, t in zip(F.D_KNOB_Y, col, names):
            wg.append(dict(kind="knob", id="deck " + p, param=p, cx=x, cy=y, wx=x, wy=y + F.WIN_DY, ww=F.WIN_W, wh=F.WIN_H, size=F.D_KNOB, style="deck", label=t, lx=x,
                           ly=y + F.NAME_DY))
    x = F.COL_X[0]
    y0, y1 = F.REC_KEYS
    wg.append(key("Blend", 1, 1, x, (y0 + y1) / 2, F.LOCK_W, y1 - y0 + F.REC_H, "deck", F.LIT, momentary=True, draw=blend_legend, label="BLENDER", lx=x, ly=F.REC_Y))
    wg.append(key("Active", 1, 1, x, F.LOCK_Y, F.LOCK_W, F.LOCK_H, "deck", F.LIT, text="ACTIVE", sizes=[19]))
    for x, lane in zip(F.COL_X[1:], LANES):
        for i, r in enumerate(RECIPES[lane]):
            wg.append(key(lane + " Recipe", i, 4, x + (i % 2 * 2 - 1) * F.REC_DX, F.REC_KEYS[i // 2], F.REC_W, F.REC_H, "deck", F.LIT, text=r, sizes=[17]))
        wg[-1].update(label="RECIPE", lx=x, ly=F.REC_Y)
        wg.append(key(lane + " Lock", 1, 1, x, F.LOCK_Y, F.LOCK_W, F.LOCK_H, "deck", F.LIT, draw=lock_legend))
    return wg


def shape_widgets():
    wg = []
    words = {"Body Drive": "DRIVE", "Edge Drive": "DRIVE", "Body Cut": "LOW CUT", "Edge Reso": "RESO"}
    for x, col in zip(F.SCOL_X, SHAPE):
        for y, p in zip(F.SROW_Y, col):
            q = T.TABLE[P[p]]
            if "choices" not in q:
                wg.append(dict(kind="knob", id="shape " + p, param=p, cx=x - 68, cy=y, wx=x + 54, wy=y + 16, ww=F.S_WIN_W, wh=F.S_WIN_H, size=F.S_KNOB, style="shape",
                               label=words.get(p, p.upper()), lx=x + 54, ly=y - 17))
                continue
            n = len(q["choices"])
            pitch = {2: 128, 3: 88, 4: 70}[n]
            for i, t in enumerate(q["choices"]):
                wg.append(key(p, i, n, x + (i - (n - 1) / 2) * pitch, y + 14, pitch - 8, 52, "shape", F.LIT, text=t, sizes=[21]))
            wg[-1].update(label={"Oct": "OCTAVE", "Mode": "MODE", "Route": "FED FROM"}[p.split(" ")[-1]], lx=x, ly=y - 32)
    return wg


def lcd_at(ch):
    """Screen pixel of the display's top left dot: whole pixels, so every dot stays sharp."""
    x, y = ch.at(F.SCREEN[0] + F.SCREEN[2] / 2, F.SCREEN[1] + F.SCREEN[3] / 2, "back")
    return int(round(x - F.SCREEN[2] / 2)), int(round(y - F.SCREEN[3] / 2))


def lay_display(im, ch):
    """The unlit parts of the display on the black glass: its paper with a dark rim, and the plait."""
    x, y = lcd_at(ch)
    w, h = F.SCREEN[2:]
    im = im.convert("RGBA")
    d = ImageDraw.Draw(im)
    for k, c in ((7, (17, 17, 19)), (6, (24, 23, 27)), (5, lcd.PAPER)):
        d.rounded_rectangle([x - k, y - k, x + w + k - 1, y + h + k - 1], radius=3, fill=c + (255,))
    im.alpha_composite(lcd.background(), (x, y))
    return im


def face_extra(ch):
    """The live parts of the display: per path its name (reversed out of a bar while it is locked) and its recipe."""
    out = []
    x0, y0 = lcd_at(ch)
    for i, lane in enumerate(LANES):
        x = x0 + (i * lcd.CELL + 1) * lcd.DOT
        for what, p, film, n, row in (("lock", lane + " Lock", lcd.head_strip("ABC"[i], lane.upper()), 2, lcd.HEAD_Y - 2), ("recipe", lane + " Recipe", lcd.name_strip(RECIPES[lane]), 4, lcd.NAME_Y)):
            out.append(dict(kind="film", param=p, name="%s %s" % (lane, what), box=[x, y0 + row * lcd.DOT, film.width, film.height // n], strip="lcd_%s_%s.png" % (lane.lower(), what),
                            frames=n, film=film))
    return out


# ------------------------------------------------------------------------------------------------------------------
# TUI
# ------------------------------------------------------------------------------------------------------------------
def film_image(image, frames):
    return obj(("version", 2), ("imageType", "FilmStrip"), ("colour", "0"), ("image", image), ("numFrames", frames), ("handleName", "Data"))


def page_children(widgets, extra=()):
    kids = []
    order = {"led": 0, "knob": 2, "button": 3, "stomp": 4}
    for w in sorted(widgets, key=lambda w_: order[w_["kind"]]):
        kids.append(skin.entry_for(w, H, [("Data", H(w["param"]))]))
    for w in extra:
        kids.append(entry(w["name"] + " dots", "Image", film_image(w["strip"], w["frames"]), R % tuple(w["box"]), "No", "Hide", "Always", remap=[("Data", H(w["param"]))]))
    return kids


def tab(name, k, kids, bg, rects):
    return obj(("version", 1), ("tabName", name), ("fnKeyIndex", k), ("fnKeySubIndex", 0),
               ("componentDefinition", component_definition([], kids, BGC, bg_image=bg)), ("qlinkBoundsData", rects))


def frames_for(ch, widgets, columns, xs, half, top, foot, pad=4):
    """One frame per column: its live parts with the same room left and right, from under the heading to the foot."""
    out = []
    for x, names in zip(xs, columns):
        b = [q.get("cell") or q["box"] for q in widgets if q["param"] in names and abs(q["cx"] - x) < half]
        x0, x1 = min(v[0] for v in b) - pad, max(v[0] + v[2] for v in b) + pad
        y0, y1 = round(ch.at(x, top)[1]), round(ch.at(x, foot)[1])
        out.append("%d %d %d %d" % (x0, y0, x1 - x0, y1 - y0))
    return out


def one_name_each(*pages):
    """One definition per name: a second knob would silently take the first one's picture and value."""
    seen = [skin.ident(w) for page in pages for w in page if w["kind"] == "knob"]
    seen += [c["param"] for c in bent_spec.SPEC["top"] + bent_spec.SPEC["bottom"]]
    twice = sorted({c for c in seen if seen.count(c) > 1})
    if twice:
        raise SystemExit("make_skin: two controls share a component name: %s" % twice)


def build_tui(face, fextra, frects, shape, srects):
    defs = list(skin.defs(face + shape, VALUE_COL, toggle_overlay="").items())
    defs.append(("knob overlay", overlay_component("KnobOverlay", knob_overlay_data(False), BGC)))
    bdefs, bchildren, brects = bent_board.tui_page(bent_spec.SPEC, H)
    clash = {k for k, _ in defs} & set(bdefs)
    if clash:
        raise SystemExit("make_skin: component names used on two pages: %s" % sorted(clash))
    defs.extend(bdefs.items())
    tabs = [tab("PEDAL", 0, page_children(face, fextra), "bg_pedal.png", frects), tab("SHAPE", 1, page_children(shape), "bg_shape.png", srects),
            tab("BENT", 2, bchildren, "bg_bent.png", brects)]
    repl = [obj(("key", H(p["name"])), ("value", list(p["choices"]))) for p in T.TABLE if "choices" in p]
    page = obj(("version", 1),
               ("componentDefinitions", obj(("version", 2), ("importFiles", []),
                                            ("localComponentDefinitions", [obj(("key", k), ("value", v)) for k, v in defs]))),
               ("replacementStrings", repl), ("info", obj(("version", 1), ("type", "CompleteDescription"))), ("tabs", tabs))
    return obj(("pageData", page))


def build_qlinks():
    def qmap(cols):
        m = {}
        for c, names in enumerate(cols):
            for r, p in enumerate(names):
                m[13 + c - 4 * r] = P[p]
        return Obj(("Q-Link %d" % q, m.get(q, -1)) for q in range(1, 17))

    maps = [DECK, SHAPE, bent_spec.qlink_columns(bent_spec.SPEC)]
    entries = [obj(("Tab", k + 1), ("SubTab", 1), ("Bank Direction", "Column"), ("Q-Links", qmap(c))) for k, c in enumerate(maps)]
    return obj(("version", 4), ("info", obj(("version", 1), ("type", "CompleteDescription"))),
               ("Screen Mode Q-Links", obj(("version", 4), ("map", entries))), ("Program Mode Q-Links", qmap(DECK)))


# ------------------------------------------------------------------------------------------------------------------
def render_preview(bg, widgets, extra, assets, qrects=(), change=None):
    vals, texts = dict(DEMO), dict(DEMO_TEXT)
    for n, v in (change or {}).items():                      # other settings, in plain units
        vals[n], texts[n] = T.norm(T.TABLE[P[n]], v), T.text(T.TABLE[P[n]], v)
    im = bg.convert("RGBA")
    f = ImageFont.truetype(F.SEMI, 20)
    for kind in ("led", "knob", "button"):
        for w in widgets:
            if w["kind"] == kind:
                skin.preview(im, w, assets, lambda p: float(vals[p]), texts[w["param"]], f, VALUE_COL)
    for w in extra:
        im.alpha_composite(stomp3d.frame(w["film"], int(round(vals[w["param"]] * (w["frames"] - 1))), w["frames"]), tuple(w["box"][:2]))
    d = ImageDraw.Draw(im)
    for q in qrects:
        x, y, w_, h = map(int, q.split())
        d.rounded_rectangle([x, y, x + w_, y + h], radius=10, outline=(255, 162, 26, 255), width=3)
    return im


def check_params(path):
    with open(path, encoding="utf-8") as f:
        have = json.load(f)["params"]
    # Host probing omits momentary switches and numeric octave labels.
    expected = T.rows()
    if (len(have) != len(expected) or any(
            a["name"] != b["name"] or a.get("id") not in (None, b["id"]) or
            (a["choices"] != b["choices"] and (a["choices"] or b["id"] not in
             ("blend", "undo", "a_oct", "b_oct"))) for a, b in zip(have, expected))):
        sys.exit("make_skin: %s does not match tools/params.py" % path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("params")
    ap.add_argument("out")
    ap.add_argument("--preview")
    ap.add_argument("--scene", help="only write a 3D scene for tools/stomp3d/bake.py into this folder")
    ap.add_argument("--page", default="", help='"shape" = the second baked page')
    a = ap.parse_args()
    check_params(a.params)
    one_name_each(face_widgets(), shape_widgets())
    if a.scene:
        (F.build_shape(shape_widgets()) if a.page == "shape" else F.build(face_widgets())).export(a.scene)
        return
    CH, CS = (stomp3d.Chassis(os.path.join(HERE, n)) for n in ("chassis", "chassis_shape"))
    face, shape = skin.place(CH, face_widgets()), skin.place(CS, shape_widgets())
    fextra = face_extra(CH)
    if os.path.isdir(a.out):
        shutil.rmtree(a.out)
    os.makedirs(a.out)
    assets = {}

    def save(name, im):
        assets[name] = im
        im.save(os.path.join(a.out, name), optimize=True)

    line = dict(color=(246, 248, 252), edge=(12, 12, 14, 220), r0=.30, r1=.72)
    pointers = {"face": dict(line, width=5.0), "deck": dict(line, width=4.2), "shape": dict(line, width=5.0)}
    skin.save_parts(CH, face, save, pointers, F.SEMI)
    skin.save_parts(CS, shape, save, pointers, F.SEMI)
    for w in fextra:
        save(w["strip"], w["film"])
    bgs = {"bg_pedal.png": lay_display(CH.background(), CH), "bg_shape.png": CS.background(), "bg_bent.png": bent_board.render_page(bent_spec.SPEC)}
    for n, im in bgs.items():
        im.convert("RGB").save(os.path.join(a.out, n), optimize=True)
    for n, im in bent_board.make_assets(bent_spec.SPEC).items():
        save(n, im)

    frects = frames_for(CH, face, DECK, F.COL_X, 60, F.HEAD_Y + 21, F.LOCK_Y + 32, 1)
    srects = frames_for(CS, shape, SHAPE, F.SCOL_X, 150, 89, 560)
    with open(os.path.join(a.out, "TUI.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_tui(face, fextra, frects, shape, srects)) + "\n")
    with open(os.path.join(a.out, "Q-Links.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write(dump_json(build_qlinks()) + "\n")

    if a.preview:
        os.makedirs(a.preview, exist_ok=True)
        out = lambda n, im: im.convert("RGB").save(os.path.join(a.preview, "Braidz - %s.png" % n))  # noqa: E731
        out("PEDAL (clean)", render_preview(bgs["bg_pedal.png"], face, fextra, assets))
        out("PEDAL (Q-Links)", render_preview(bgs["bg_pedal.png"], face, fextra, assets, frects))
        out("PEDAL (bent, bypassed)", render_preview(bgs["bg_pedal.png"], face, fextra, assets, (), {
            "Active": 0, "Bend": 1, "Level": -12, "Mix": 100, "Body": 0, "Edge": 100, "Space": 88, "Body Tone": 12000, "Edge Tone": 100, "Time": 800, "Body Recipe": 3,
            "Edge Recipe": 3, "Space Recipe": 1, "Body Lock": 1, "Edge Lock": 1, "Space Lock": 1}))
        out("SHAPE (clean)", render_preview(bgs["bg_shape.png"], shape, (), assets))
        out("SHAPE (Q-Links)", render_preview(bgs["bg_shape.png"], shape, (), assets, srects))
        out("BENT", bent_board.page_with_widgets(bgs["bg_bent.png"], bent_spec.SPEC, assets, bent_spec.DEMO))
    print("make_skin: %d files, %.1f KB" % (len(os.listdir(a.out)), sum(os.path.getsize(os.path.join(a.out, n)) for n in os.listdir(a.out)) / 1024))


if __name__ == "__main__":
    main()

