#!/usr/bin/env python3
"""Subset the site's three typefaces to Latin and write them as variable WOFF2.

    .venv/bin/python scripts/fonts.py

Sources are the upstream variable fonts in fonts/ (SIL Open Font License, licence files beside
them). Output goes to website/assets/fonts/ and is committed, so building the site needs no
font tooling.
"""
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "website" / "assets" / "fonts"
UNICODES = "U+0020-007E,U+00A0-00FF,U+2010-2015,U+2018-201D,U+2022,U+2026,U+2190-2193,U+2197,U+00D7,U+2192,U+2014"
FACES = {  # output: source, axes to pin or limit
    "DMSans.woff2": ("DMSans[opsz,wght].ttf", {"wght": (400, 700)}),
    "SpaceGrotesk.woff2": ("SpaceGrotesk[wght].ttf", {"wght": (500, 700)}),
    "JetBrainsMono.woff2": ("JetBrainsMono[wght].ttf", {}),
}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (source, limits) in FACES.items():
        font = TTFont(ROOT / "fonts" / source)
        if limits:
            font = instancer.instantiateVariableFont(font, limits)
        options = subset.Options(flavor="woff2", layout_features=["kern"] if "Mono" in name else ["kern", "liga", "tnum"],
                                 notdef_outline=True, name_IDs=[0, 1, 2, 3, 4, 5, 6, 13, 14])
        sub = subset.Subsetter(options)
        wanted = subset.parse_unicodes(UNICODES)
        if "Mono" in name:      # its arrows are built from ligature parts the subsetter cannot follow
            wanted = [u for u in wanted if not 0x2190 <= u <= 0x2197]
        sub.populate(unicodes=wanted)
        sub.subset(font)
        font.flavor = "woff2"
        font.save(OUT / name)
        print(name, (OUT / name).stat().st_size)
    for licence in ("DMSans-OFL.txt", "SpaceGrotesk-OFL.txt", "JetBrainsMono-OFL.txt"):
        (OUT / licence).write_bytes((ROOT / "fonts" / licence).read_bytes())


if __name__ == "__main__":
    main()
