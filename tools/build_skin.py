#!/usr/bin/env python3
"""Braidz: draw and check the skin. Skin-only preview. Use build_all.py for a complete build.

    python tools/build_skin.py

parameter table, skin + previews, map check, screen preview (build/preview/), logo check. The 3D pages are baked separately
(python tools/stomp3d/bake.py, then again with --page=shape; needs Blender); tools/chassis/ and tools/chassis_shape/ hold the
result, so this needs only Pillow and numpy. MIT, (c) 2026 GreasyCratez.
"""
from pathlib import Path
import shutil
import subprocess
import sys

PROJ = Path(__file__).resolve().parents[1]
SDK = PROJ.parents[1]


def step(title, *cmd):
    print("== " + title, flush=True)
    if subprocess.call([str(c) for c in cmd], cwd=SDK):
        sys.exit("FAILED: " + title)


def main():
    py, table = sys.executable, PROJ / "build/params.json"
    step("parameter table", py, PROJ / "tools/params.py", table)
    step("skin", py, PROJ / "tools/make_skin.py", table, PROJ / "skins", "--preview", PROJ / "docs/skin-preview")
    step("map check", py, PROJ / "tools/check_map.py")
    view = PROJ / "build/skin-view"                      # the previewer wants a built folder: the skin alone, not a plugin
    shutil.rmtree(view, ignore_errors=True)
    shutil.copytree(PROJ / "skins", view / "Plugin Skins")
    shutil.copy(PROJ / "plugin.json", view)
    step("screen preview", py, "tools/preview_ui.py", view, "--params", table, "--out", PROJ / "build/preview")
    step("logo check", py, "plugins/GreasyCratez-Handbook/tools/logo_check.py", PROJ)


if __name__ == "__main__":
    main()
