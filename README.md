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

## Showcase

`showcase.html` shows figures that `tympan` itself drew. Their sources and SVGs are copied from
`gallery/showcase/` of a Tympan checkout and are never edited here:

```console
$ python3 scripts/showcase.py ../tympan
```

## Publish

Run `python3 website/build.py` and then `python3 website/publish.py`. The publisher pushes only
the rendered `public/` tree to the `published-site` branch, which GitHub Pages serves from its
root with Jekyll disabled. There is no workflow and no remote build. The branch is never
force-pushed.

## Figures, fonts and logo

The figures on the home page are **design studies**. They are drawn by `scripts/study.py`, a small
stand-in written for this site: it reads figures in the sketched Tympan source syntax
(`website/studies/*.toml`), measures text with the real fonts, and writes SVG with outlined text
into `website/figures/`. It is not Tympan and makes no claim about it. The generated files are
committed, so building the site needs none of this.

```console
$ python3 -m venv .venv && .venv/bin/pip install fonttools brotli uharfbuzz
$ .venv/bin/python scripts/study.py    # figures and the kit's colour variables
$ .venv/bin/python scripts/brand.py    # mark and wordmark
$ .venv/bin/python scripts/fonts.py    # Latin WOFF2 subsets
```

`scripts/shot.sh` takes headless Chromium screenshots for review; `scripts/og.html` is the
source of the social card.

## Licences

The site's code is MIT (`LICENSE`). The fonts in `fonts/` and `website/assets/fonts/` are DM Sans,
Space Grotesk and JetBrains Mono, each under the SIL Open Font License 1.1 with its licence text
beside it (`website/assets/fonts/NOTICE.txt`). The wordmark and figure text are outlines of
those glyphs.
