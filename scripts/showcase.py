#!/usr/bin/env python3
"""Draw the site's figures anew with a Tympan checkout.

    python3 scripts/showcase.py ../tympan [PATH_TO_TYMPAN]

Builds that checkout's `tympan` (or uses the given binary). For each entry of website/gallery.toml, copies the source it names
and the files beside it from the checkout into website/gallery/<id>/ (an entry without one keeps the source written there),
checks it and draws its light and dark SVG and PNG (and GIF, where it is built up in steps) with the commands the gallery shows. Then draws
the sources in website/examples/ into website/examples/out/, with the report of the one it
refuses. Nothing is edited: what the site shows is what `tympan` wrote.
"""
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "website"))
from build import commands, figures  # noqa: E402

GALLERY = ROOT / "website" / "gallery"
EXAMPLES = ROOT / "website" / "examples"
DRAWN = ("readings", "refused-drawn", "fixed")


def examples(tympan):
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


def gallery(checkout, tympan):
    entries = figures()
    missing = [f["from"] for f in entries if "from" in f and not (checkout / f["from"]).is_file()]
    if missing:
        raise SystemExit("The checkout lacks:\n" + "\n".join(missing))
    for figure in entries:
        name = figure["id"]
        folder = GALLERY / name
        folder.mkdir(parents=True, exist_ok=True)
        if "from" in figure:
            shutil.copy(checkout / figure["from"], folder / f"{name}.toml")
            for file in figure.get("with", []):
                shutil.copy((checkout / figure["from"]).parent / file, folder / file)
        for old in folder.iterdir():
            if old.suffix in (".svg", ".png", ".gif"):
                old.unlink()
        for command in [f"tympan check {name}.toml " + " ".join(figure.get("args", [])), *commands(figure)]:
            run = subprocess.run([tympan, *shlex.split(command)[1:]], cwd=folder, capture_output=True, text=True)
            if run.returncode:
                raise SystemExit(f"{name}: {command}\n{run.stdout}{run.stderr}")
    print(f"drew {len(entries)} figures into {GALLERY.relative_to(ROOT)}")


def main():
    if len(sys.argv) not in (2, 3):
        raise SystemExit(__doc__)
    checkout = Path(sys.argv[1]).resolve()
    if len(sys.argv) == 3:
        tympan = Path(sys.argv[2]).resolve()
    else:
        subprocess.run(["cargo", "build", "-q", "--release", "-p", "tympan"], cwd=checkout, check=True)
        tympan = checkout / "target" / "release" / "tympan"
    gallery(checkout, tympan)
    examples(tympan)


if __name__ == "__main__":
    main()
