# tympan-dev.github.io

Source of the website for [Tympan](https://github.com/tympan-dev/tympan), a diagram typesetter
for agents. Live at <https://tympan-dev.github.io>.

## Build and preview

Python 3.11+, standard library only.

```console
$ python3 website/build.py            # renders public/ and runs the checks
$ python3 -m http.server 8000 --bind 127.0.0.1 --directory public
```

The checks cover internal links and anchors, one h1 per page, alt text, no third-party
requests and a size budget.

## Figures

Every figure on the site was drawn by `tympan` itself. The gallery is `website/gallery.toml`, one
entry a card; each figure's files and pictures are in `website/gallery/<id>/`. A source that lives
in a Tympan checkout is named there and copied; the others are written here. The home page's
smaller sources are in `website/examples/`. One script copies, checks and draws all of it, and no
picture is edited by hand:

```console
$ python3 scripts/showcase.py ../tympan       # needs cargo, as Tympan does
```

To add a figure, add its entry (and, if it is new, its `<id>.toml`) and run the script.
`gallery.html` needs no script to be read; `assets/gallery.js` adds tabs, copy buttons, Esc and
focus. `showcase.html` sends old links on to it.

`website/examples/refused.toml` is a figure the checker refuses, shown with its real report.
`refused-drawn.toml` is the same file with both findings allowed, so that the fault can be seen.
The results are committed, so building the site needs none of this.

## The installer

`website/install.sh` is the `install.sh` of the latest Tympan release, byte for byte; the build
copies it to the root of the site. Replace it when a release changes it.

## Publish

Run `python3 website/build.py` and then `python3 website/publish.py`. The publisher pushes only
the rendered `public/` tree to the `published-site` branch, which GitHub Pages serves from its
root with Jekyll disabled. There is no workflow and no remote build. The branch is never
force-pushed.

## Fonts and logo

```console
$ python3 -m venv .venv && .venv/bin/pip install fonttools brotli uharfbuzz
$ .venv/bin/python scripts/brand.py    # mark and wordmark
$ .venv/bin/python scripts/fonts.py    # Latin WOFF2 subsets
```

`scripts/shot.sh` takes headless Chromium screenshots for review; `scripts/og.html` is the
source of the social card, `website/assets/og.png`.

## Licences

The site's code is MIT (`LICENSE`). The fonts in `fonts/` and `website/assets/fonts/` are DM Sans,
Space Grotesk and JetBrains Mono, each under the SIL Open Font License 1.1 with its licence text
beside it (`website/assets/fonts/NOTICE.txt`). The wordmark and figure text are outlines of
those glyphs.
