#!/usr/bin/env python3
"""python tools/check_map.py    Reads the finished skins/ and stops when a parameter is on no page, when a Q-Link bank is not a
column in the order of the design brief's tables, or when the Knob FX map does not name the right parameters.
MIT, (c) 2026 GreasyCratez."""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import params as T  # noqa: E402

# the tables of briefs/Braid-brief.md, as parameter ids, columns top to bottom
BRIEF = {"PEDAL": ["level mix blend active", "a_gain a_tone a_recipe a_lock", "b_gain b_tone b_recipe b_lock", "c_gain c_time c_recipe c_lock"],
         "SHAPE": ["attack release gate glide", "a_drive a_cut a_oct a_mode", "b_drive b_res b_oct b_mode", "c_send c_feedback c_damp c_route"],
         "BENT": ["b_sag b_fray b_smear b_slip", "b_swap b_dust b_bus b_bend"]}
KNOBFX = [("knobs", ["mix", "a_gain", "b_gain"]), ("shiftKnobs", ["c_gain", "c_time", "c_recipe"])]


def load(*p):
    with open(os.path.join(PROJ, *p), encoding="utf-8") as f:
        return json.load(f)


ids = [p["id"] for p in T.TABLE]
bad = []
tabs = load("skins", "TUI.json")["pageData"]["tabs"]
used = {}
for t in tabs:
    for n in set(re.findall(r'"Parameter (\d+)"', json.dumps(t))):
        used.setdefault(int(n), []).append(t["tabName"])
bad += ["%s is on no page" % ids[i] for i in range(len(ids)) if i not in used]
bad += ["the skin uses parameter %d, which does not exist" % i for i in used if i >= len(ids)]
for q in load("skins", "Q-Links.json")["Screen Mode Q-Links"]["map"]:
    name = tabs[q["Tab"] - 1]["tabName"]
    want = {k: -1 for k in range(1, 17)}
    for c, col in enumerate(BRIEF[name]):
        for r, i in enumerate(col.split()):
            want[13 + c - 4 * r] = ids.index(i)
    have = {int(k.split()[-1]): v for k, v in q["Q-Links"].items()}
    if q["Bank Direction"] != "Column" or have != want:
        bad.append("%s: the Q-Links are not the brief's columns" % name)
pj = load("plugin.json")
for k, want in KNOBFX:
    if [ids[e["parameter"]] for e in pj[k]] != want:
        bad.append("plugin.json %s: not %s" % (k, want))
print("\n".join("ERROR: " + b for b in bad) or "check_map: %d parameters, all on a page; Q-Links and Knob FX as in the brief" % len(ids))
sys.exit(1 if bad else 0)
