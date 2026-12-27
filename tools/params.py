#!/usr/bin/env python3
"""Braidz's one parameter table. Everything else (skin, previews, checks) reads it from here.

    python tools/params.py [out.json]        writes build/params.json, the format a real build writes

id, ranges, defaults and choices come from briefs/Braid-brief.md where it gives them; the rest is "proposed" (docs/DESIGN.md
lists which). The engine must match this table, order included.
MIT, (c) 2026 GreasyCratez.
"""
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
NAME, UID, VERSION = "Braidz", "GBrD", 1


def knob(id, name, unit, lo, hi, default, log=False, digits=0):
    return dict(id=id, name=name, unit=unit, lo=lo, hi=hi, value=default, log=log, digits=digits, kind="float" if log else "int")


def choice(id, name, choices, default=0):
    return dict(id=id, name=name, unit="", choices=choices, value=default, kind="choice")


def switch(id, name, default=0):
    return dict(id=id, name=name, unit="", choices=["Off", "On"], value=default, kind="bool")


BODY = ["Velvet", "Wire", "Reed", "Brass"]
EDGE = ["Halo", "Glass", "Flute", "Hollow"]
SPACE = ["Mist", "Orbit", "Rain", "Dusk"]

TABLE = [
    # MASTER
    knob("level", "Level", "dB", -12, 12, 0), knob("mix", "Mix", "%", 0, 100, 50), switch("blend", "Blend"), switch("active", "Active", 1),
    # BODY, EDGE, SPACE
    knob("a_gain", "Body", "%", 0, 100, 72), knob("a_tone", "Body Tone", "Hz", 100, 12000, 1800, True), choice("a_recipe", "Body Recipe", BODY), switch("a_lock", "Body Lock"),
    knob("b_gain", "Edge", "%", 0, 100, 54), knob("b_tone", "Edge Tone", "Hz", 100, 12000, 5200, True), choice("b_recipe", "Edge Recipe", EDGE, 1), switch("b_lock", "Edge Lock"),
    knob("c_gain", "Space", "%", 0, 100, 40), knob("c_time", "Time", "ms", 40, 800, 320, True), choice("c_recipe", "Space Recipe", SPACE, 2), switch("c_lock", "Space Lock"),
    switch("undo", "Undo"),
    # SHAPE: INPUT, BODY, EDGE, SPACE
    knob("attack", "Attack", "ms", 1, 500, 8, True), knob("release", "Release", "ms", 20, 3000, 240, True), knob("gate", "Gate", "dB", -80, -20, -60), knob("glide", "Glide", "ms", 0, 500, 40),
    knob("a_drive", "Body Drive", "%", 0, 100, 35), knob("a_cut", "Body Cut", "Hz", 20, 500, 40, True), choice("a_oct", "Body Oct", ["-1", "0", "+1"], 1), choice("a_mode", "Body Mode", ["Drive", "Pulse"]),
    knob("b_drive", "Edge Drive", "%", 0, 100, 30), knob("b_res", "Edge Reso", "%", 0, 100, 42), choice("b_oct", "Edge Oct", ["0", "+1", "+2"], 1), choice("b_mode", "Edge Mode", ["Rect", "Reso", "Saw"]),
    knob("c_send", "Send", "%", 0, 100, 80), knob("c_feedback", "Feedback", "%", 0, 90, 38), knob("c_damp", "Damp", "%", 0, 100, 45), choice("c_route", "Route", ["Input", "A", "B", "A+B"]),
    # BENT
    knob("b_sag", "Sag", "%", 0, 100, 0), knob("b_fray", "Fray", "%", 0, 100, 0), knob("b_smear", "Smear", "%", 0, 100, 0), knob("b_slip", "Slip", "%", 0, 100, 0),
    knob("b_swap", "Swap", "%", 0, 100, 0), knob("b_dust", "Dust", "%", 0, 100, 0), choice("b_bus", "Bus", ["Clean", "Series", "Split"]), switch("b_bend", "Bend"),
]
INDEX = {p["name"]: i for i, p in enumerate(TABLE)}
if len(INDEX) != len(TABLE) or len({p["id"] for p in TABLE}) != len(TABLE):
    raise SystemExit("params: a name or an id is used twice")


def norm(p, v=None):
    v = p["value"] if v is None else v
    if "choices" in p:
        return v / (len(p["choices"]) - 1)
    if p["log"]:
        return math.log(v / p["lo"]) / math.log(p["hi"] / p["lo"])
    return (v - p["lo"]) / (p["hi"] - p["lo"])


def text(p, v=None, unit=True):
    v = p["value"] if v is None else v
    if "choices" in p:
        return p["choices"][int(v)]
    s = "%d" % round(v)
    return s + (" " + p["unit"] if unit and p["unit"] else "")


def rows():
    out = []
    for i, p in enumerate(TABLE):
        r = dict(index=i, id=p["id"], name=p["name"], label=p["unit"], display=text(p, unit=False), default=round(norm(p), 6), automatable=True, kind=p["kind"],
                 choices=p.get("choices", []))
        if p["kind"] == "int":
            r.update(min=p["lo"], max=p["hi"])
        out.append(r)
    return out


def write(path):
    head = dict(name=NAME, vendor="GreasyCratez", uid=UID, uidInt=int.from_bytes(UID.encode(), "big"), version=VERSION, isInstrument=False, numInputs=2, numOutputs=2,
                numPrograms=1, mpe=False, programs=["Init"])
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump({**head, "params": rows()}, f, indent=2)
        f.write("\n")


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "build", "params.json")
    write(out)
    print("params: %d parameters -> %s" % (len(TABLE), os.path.normpath(out)))
