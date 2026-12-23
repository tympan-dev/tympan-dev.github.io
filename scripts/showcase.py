#!/usr/bin/env python3
"""Bring the site's figures up to date from a Tympan checkout.

    python3 scripts/showcase.py ../tympan

Copies each showcase figure's source and its light and dark SVG, as committed in
gallery/showcase/ there, into website/showcase/. Then builds that checkout's `tympan` and has it
draw the sources in website/examples/ into website/examples/out/, with the report of the one it
refuses. Nothing is edited: what the site shows is what `tympan` wrote.
"""
import shutil
import subprocess
import sys
from pathlib import Path

FIGURES = ("observatory", "orchard", "bakery", "sourdough")
ROOT = Path(__file__).resolve().parents[1]
TO = ROOT / "website" / "showcase"
EXAMPLES = ROOT / "website" / "examples"
DRAWN = ("readings", "refused-drawn", "fixed")


def examples(checkout):
    subprocess.run(["cargo", "build", "-q", "--release", "-p", "tympan"], cwd=checkout, check=True)
    tympan = checkout.resolve() / "target" / "release" / "tympan"
    out = EXAMPLES / "out"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    for name in DRAWN:
        subprocess.run([tympan, "render", f"{name}.toml", "-o", f"out/{name}.svg", "--themes", "light,dark"],
                       cwd=EXAMPLES, check=True, stdout=subprocess.DEVNULL)
    refused = subprocess.run([tympan, "check", "refused.toml", "--format", "text"],
                             cwd=EXAMPLES, capture_output=True, text=True)
    if refused.returncode != 1:
        raise SystemExit(f"refused.toml should be refused:\n{refused.stdout}")
    (out / "refused.txt").write_text(refused.stdout)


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
    examples(Path(sys.argv[1]))


if __name__ == "__main__":
    main()
