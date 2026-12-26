#!/usr/bin/env python3
"""Make the fonts of the tablets from the fonts of the wall.

The wall and the pages load one small variable font per family. Android gets one plain
file per weight, which every version and every test renders the same way. Run this again
after a font of the wall changed:

    pip install fonttools brotli
    python scripts/build_tablet_fonts.py
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parent.parent
WALL = ROOT / "pi-server" / "static" / "fonts"
TABLETS = ROOT / "android" / "look" / "src" / "main"
WEIGHTS = {
    "baloo-2": {"bold": 700, "extrabold": 800},
    "nunito": {"semibold": 600, "bold": 700, "extrabold": 800},
}


def main() -> int:
    fonts = TABLETS / "res" / "font"
    licences = TABLETS / "assets" / "licences"
    for folder in (fonts, licences):
        folder.mkdir(parents=True, exist_ok=True)
    for family, weights in WEIGHTS.items():
        for name, weight in weights.items():
            font = instantiateVariableFont(TTFont(WALL / f"{family}.woff2"), {"wght": weight})
            font.flavor = None
            # Android asks for lower case letters, digits and underscores.
            target = fonts / f"{family.replace('-', '')}_{name}.ttf"
            font.save(target)
            print(f"{target.name} {target.stat().st_size // 1024} KB")
        shutil.copyfile(WALL / f"{family}-OFL.txt", licences / f"{family}-OFL.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
