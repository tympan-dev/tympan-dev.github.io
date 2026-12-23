#!/usr/bin/env python3
"""Copy the showcase figures from a Tympan checkout into website/showcase/.

    python3 scripts/showcase.py ../tympan

Takes each figure's source and its light and dark SVG, as committed in gallery/showcase/ there.
Nothing is edited: what the site shows is what `tympan` wrote.
"""
import shutil
import sys
from pathlib import Path

FIGURES = ("observatory", "orchard", "bakery", "sourdough")
ROOT = Path(__file__).resolve().parents[1]
TO = ROOT / "website" / "showcase"


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    gallery = Path(sys.argv[1]) / "gallery" / "showcase"
    wanted = [gallery / f"{name}.toml" for name in FIGURES]
    wanted += [gallery / "renders" / f"{name}.{theme}.svg" for name in FIGURES for theme in ("light", "dark")]
    missing = [str(path) for path in wanted if not path.is_file()]
    if missing:
        raise SystemExit("Missing:\n" + "\n".join(missing))
    TO.mkdir(parents=True, exist_ok=True)
    for old in TO.iterdir():
        old.unlink()
    for path in wanted:
        shutil.copy(path, TO / path.name)
    print(f"copied {len(wanted)} files into {TO.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
