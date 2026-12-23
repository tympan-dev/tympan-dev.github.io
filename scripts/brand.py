#!/usr/bin/env python3
"""Write the Tympan mark, wordmark and favicon as SVG (outlined, no font needed to view).

    .venv/bin/python scripts/brand.py

The mark is two boxes joined by an elbow, on a plate. The wordmark is set in Space Grotesk
Bold (SIL Open Font License) and converted to outlines.
"""
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

FONT = Path(__file__).resolve().parents[1] / "fonts" / "SpaceGrotesk[wght].ttf"
OUT = Path(__file__).resolve().parents[1] / "website" / "assets" / "brand"
IRIS, INK, PAPER = "#6D3FE8", "#151C34", "#EEF0F8"


def mark(x=0, y=0, s=1.0, plate=IRIS, fg="#FFFFFF"):
    return (f'<g transform="translate({x} {y}) scale({s})">'
            f'<rect width="32" height="32" rx="8" fill="{plate}"/>'
            f'<rect x="6" y="6" width="9" height="9" rx="2.25" fill="{fg}"/>'
            f'<rect x="17" y="17" width="9" height="9" rx="2.25" fill="{fg}" fill-opacity=".55"/>'
            f'<path d="M15 10.5H19.5a2 2 0 0 1 2 2V17" fill="none" stroke="{fg}" stroke-width="2.25"/></g>')


def word(color):
    """"tympan" in Space Grotesk Bold at 30 px, tracked in by 25/1000 em: its width and outlines."""
    font = instancer.instantiateVariableFont(TTFont(FONT), {"wght": 700})
    data = BytesIO()
    font.save(data)
    upem = font["head"].unitsPerEm
    glyphs, order = font.getGlyphSet(), font.getGlyphOrder()
    buffer = hb.Buffer()
    buffer.add_str("tympan")
    buffer.guess_segment_properties()
    hb.shape(hb.Font(hb.Face(data.getvalue())), buffer, {"kern": True, "liga": True})
    track = -25 * upem // 1000
    x, paths = 0, []
    for info, position in zip(buffer.glyph_infos, buffer.glyph_positions):
        pen = SVGPathPen(glyphs, ntos=lambda v: f"{v:g}")
        glyphs[order[info.codepoint]].draw(pen)
        paths.append(f'<path transform="translate({x + position.x_offset} 0)" d="{pen.getCommands()}"/>')
        x += position.x_advance + track
    s = 30 / upem
    width = (x - track) * s
    return width, f'<g transform="translate(42 25.5) scale({s:.6g} -{s:.6g})" fill="{color}">{"".join(paths)}</g>'


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    head = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Tympan">'
    (OUT / "tympan-mark.svg").write_text(head.format(w=32, h=32) + mark() + "</svg>\n")
    for name, color in (("tympan-logo", INK), ("tympan-logo-dark", PAPER)):
        width, glyphs = word(color)
        w = round(42 + width + 2)
        (OUT / f"{name}.svg").write_text(head.format(w=w, h=34) + mark(0, 1) + glyphs + "</svg>\n")
    print("brand ok")


if __name__ == "__main__":
    main()
