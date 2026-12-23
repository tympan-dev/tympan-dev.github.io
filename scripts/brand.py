#!/usr/bin/env python3
"""Write the Tympan mark, wordmark and favicon as SVG (outlined, no font needed to view).

    .venv/bin/python scripts/brand.py

The mark is two boxes joined by an elbow, on a plate. The wordmark is set in Space Grotesk
Bold (SIL Open Font License) and converted to outlines.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import study  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "website" / "assets" / "brand"
IRIS, INK, PAPER = "#6D3FE8", "#151C34", "#EEF0F8"


def mark(x=0, y=0, s=1.0, plate=IRIS, fg="#FFFFFF"):
    return (f'<g transform="translate({x} {y}) scale({s})">'
            f'<rect width="32" height="32" rx="8" fill="{plate}"/>'
            f'<rect x="6" y="6" width="9" height="9" rx="2.25" fill="{fg}"/>'
            f'<rect x="17" y="17" width="9" height="9" rx="2.25" fill="{fg}" fill-opacity=".55"/>'
            f'<path d="M15 10.5H19.5a2 2 0 0 1 2 2V17" fill="none" stroke="{fg}" stroke-width="2.25"/></g>')


def word(color):
    study.TEXT["word"] = ("display", 700, 30, -25)
    run = study.shape("tympan", "word")
    s = run.size / run.face.upem
    paths = "".join(f'<path transform="translate({gx} 0)" d="{run.face.path(g)}"/>' for g, gx in run.glyphs)
    return run.width, f'<g transform="translate(42 25.5) scale({s:.6g} -{s:.6g})" fill="{color}">{paths}</g>'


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
