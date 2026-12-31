#!/usr/bin/env python3
"""Render the static site into public/ (stdlib only), then check it.

    python3 website/build.py            # build + check
    python3 -m http.server 8000 --bind 127.0.0.1 --directory public

Pages are website/pages/*.html: `key: value` header lines, a blank line, then the body.
The body may use {{shot:DIR:NAME}} (the light and dark SVG of a figure), {{gallery}} (the cards
and opened figures of website/gallery.toml), {{toml:FILE}}, {{text:FILE}} and {{pixels:KIND}}. Every
figure was drawn by Tympan; scripts/showcase.py brings them up to date.

Checks: internal links and anchors resolve, one h1 per page, no third-party requests,
a size budget, and no leftover placeholders.
"""
import html, re, shutil, sys, tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "website"
PUBLIC = ROOT / "public"
SITE = "https://tympan.dev"
ORG = "https://github.com/tympan-dev/"
REPO = "https://github.com/tympan-dev/tympan"
FRISKET_REPO = "https://github.com/tympan-dev/frisket"
HTML_BUDGET = 100_000   # bytes a page
DOCUMENTS_BUDGET = 160_000
GALLERY_BUDGET = 300_000   # the gallery holds every figure's files


def read_page(path):
    head, _, body = path.read_text().partition("\n\n")
    return dict(line.split(": ", 1) for line in head.splitlines()), body


TOML = re.compile(r'''
    (?P<c>\#[^\n]*)
  | (?P<s>"""(?s:.*?)""" | '''+"'''"+r'''(?s:.*?)'''+"'''"+r''' | "(?:\\.|[^"\\\n])*" | '[^'\n]*')
  | (?P<k>^\[\[?[^\]\n]+\]\]?$)
  | (?P<n>(?<![\w.+-])(?:true|false|[+-]?(?:nan|inf|\d[\w.:+-]*))(?![\w-])(?!\s*=))
''', re.M | re.X)


def toml_hl(text):
    """A TOML file with its comments, strings, table names, numbers and booleans marked."""
    def esc(part):
        return html.escape(part, quote=False)
    text, out, done = text.strip("\n"), [], 0
    for m in TOML.finditer(text):
        out += [esc(text[done:m.start()]), f'<span class="{m.lastgroup}">{esc(m.group())}</span>']
        done = m.end()
    out.append(esc(text[done:]))
    # A long description wraps under itself; the text, and so what is copied, stays as it is.
    return re.sub(r"^(alt = .{40,})$", r'<span class="long">\1</span>', "".join(out), flags=re.M)


def json_hl(text):
    text = html.escape(text, quote=False)
    text = re.sub(r'("[^"]*")(\s*:)', r'<span class="k">\1</span>\2', text)
    text = re.sub(r'(: )("[^"]*")', r'\1<span class="s">\2</span>', text)
    text = re.sub(r'(: )(-?\d[\d.]*)', r'\1<span class="n">\2</span>', text)
    return text.replace("false", '<span class="x">false</span>')


def pixels(kind):
    """A magnified pixel grid: a 2-unit edge and a 1-unit border at 78%, scaled or snapped."""
    cols, rows, c = 11, 8, 26
    rules = {"scaled": [(1, 1.0), (2, 0.56), (5, 0.78)], "snapped": [(1, 1.0), (2, 1.0), (5, 1.0)]}[kind]
    cells = [f'<rect class="px-bg" width="{cols * c}" height="{rows * c}"/>']
    for row, cover in rules:
        cells.append(f'<rect class="px-ink" x="{c}" y="{row * c}" width="{(cols - 1) * c}" height="{c}" opacity="{cover}"/>')
    lines = "".join(f'<path d="M{i * c + .5} 0V{rows * c}"/>' for i in range(cols + 1))
    lines += "".join(f'<path d="M0 {i * c + .5}H{cols * c}"/>' for i in range(rows + 1))
    label = "Magnified pixels: " + ("partial rows are pale" if kind == "scaled" else "every row is solid")
    return (f'<svg viewBox="0 0 {cols * c + 1} {rows * c + 1}" width="{cols * c + 1}" height="{rows * c + 1}" role="img" aria-label="{label}">'
            f'{"".join(cells)}<g class="px-grid" fill="none" stroke-width="1">{lines}</g></svg>')


def size(svg):
    return tuple(map(int, re.search(r'width="(\d+)" height="(\d+)"', svg[:300]).groups()))


def shot(directory, name, steps=False):
    """A figure Tympan drew, light and dark, each a link to itself at full size. One built up in
    steps plays them, but stands still for a visitor who asks for less motion."""
    images = []
    for theme in ("light", "dark"):
        file = f"{directory}/{name}.{theme}.svg"
        svg = (SRC / file).read_text()
        width, height = size(svg)
        alt = html.escape(html.unescape(re.search(r"<desc>(.*?)</desc>", svg, re.S).group(1)), quote=True)
        # On a narrow screen a wide figure keeps a size at which it can be read, and its card scrolls.
        least = f"min-width:{max(640, round(width * 0.7))}px;" if width > 640 else ""
        image = (f'<img src="{file}" alt="{alt}" width="{width}" '
                 f'height="{height}" style="{least}--w:{width}px" loading="lazy">')
        if steps:
            image = (f'<picture><source media="(prefers-reduced-motion: no-preference)" '
                     f'srcset="{directory}/{name}.{theme}.gif">{image}</picture>')
        images.append(f'<a class="{theme}" href="{file}">{image}</a>')
    return f'<div class="shot">{"".join(images)}</div>'


def figures():
    """The gallery's entries, each with the files it is made of."""
    entries = tomllib.loads((SRC / "gallery.toml").read_text())["figure"]
    for figure in entries:
        figure["files"] = [f"{figure['id']}.toml", *figure.get("with", [])]
    return entries


def outputs(figure):
    kinds = ("svg", "png", "gif") if figure.get("steps") else ("svg", "png")
    return [f"{figure['id']}.{theme}.{kind}" for theme in ("light", "dark") for kind in kinds]


def commands(figure):
    """The commands that draw a figure; scripts/showcase.py runs exactly these."""
    name = figure["id"]
    start = " ".join(["tympan render", f"{name}.toml", *figure.get("args", [])])
    drawn = [f"{start} -o {name}.svg --themes light,dark",
             f"{start} -o {name}.png --themes light,dark --scale 2"]
    if figure.get("steps"):
        drawn.append(f"{start} -o {name}.gif --themes light,dark --scale 2")
    return drawn


def needs(figure):
    """What a figure asks for that the released Tympan lacks, said where the visitor meets it."""
    return f'<span class="needs">{html.escape(figure["needs"])}</span>' if "needs" in figure else ""


def card(figure):
    name = figure["id"]
    images, flat, tall = [], "", ""
    for theme in ("light", "dark"):
        file = f"gallery/{name}/{name}.{theme}.svg"
        width, height = size((SRC / file).read_text())
        # Where cards are one to a row, a picture wider than 4:3 gets a card of its own height.
        flat = " flat" if width * 3 > height * 4 else ""
        # Where cards are two to a row, a tall picture takes two rows, with other cards beside it.
        tall = " tall" if height * 10 > width * 11 else ""
        images.append(f'<img class="{theme}" src="{file}" alt="" width="{width}" height="{height}" loading="lazy">')
    wide = " wide" if figure.get("wide") else ""
    return (f'<li class="card{wide}{tall}" data-kind="{figure["kind"]}" id="c-{name}"><a href="#{name}">'
            f'<span class="pic{flat}">{"".join(images)}</span><span class="card-name">{html.escape(figure["name"])}</span> '
            f'<span class="card-words">{html.escape(figure["words"])}</span>{needs(figure)}</a></li>')


def code(title, body):
    return f'<div class="code"><header><span>{title}</span></header><pre tabindex="0">{body}</pre></div>'


def view(figure):
    """One figure opened: large, with every file it is made of and the command that draws it."""
    name = figure["id"]
    files = "".join(code(file, toml_hl(text) if file.endswith(".toml") else html.escape(text.rstrip("\n"), quote=False))
                    for file in figure["files"]
                    for text in [(SRC / "gallery" / name / file).read_text()])
    links = "".join(f'<span class="{theme}"><a href="gallery/{name}/{name}.{theme}.svg">SVG</a>'
                    f'<a href="gallery/{name}/{name}.{theme}.png">PNG</a>'
                    + (f'<a href="gallery/{name}/{name}.{theme}.gif">GIF</a>' if figure.get("steps") else "")
                    + "</span>" for theme in ("light", "dark"))
    return f"""<article class="view" id="{name}" aria-labelledby="{name}-name">
<div class="inner">
<header><div><h2 id="{name}-name" tabindex="-1">{html.escape(figure["name"])}</h2><p>{html.escape(figure["words"])}</p>{needs(figure)}</div>
<a class="close" href="#c-{name}">Close</a></header>
{shot(f"gallery/{name}", name, figure.get("steps", False))}
<p class="get">Download {links}</p>
<div class="files">{files}</div>
{code("Draw it", html.escape(chr(10).join(commands(figure)), quote=False))}
</div>
</article>"""


def gallery():
    entries = figures()
    kinds = "".join(f'<label><input type="radio" name="kind" id="f-{key}"{" checked" if key == "all" else ""}>{text}</label>'
                    for key, text in (("all", "All"), ("diagram", "Diagrams"), ("sequence", "Sequences"), ("timeline", "Timelines"), ("chart", "Charts")))
    cards = "\n".join(map(card, entries))
    views = "\n".join(map(view, entries))
    return f"""<div class="index">
<fieldset class="filters"><legend>Show</legend>{kinds}</fieldset>
<ul class="cards">
{cards}
</ul>
</div>
{views}"""


def text_hl(text):
    """A report as `--format text` prints it, its codes marked."""
    text = html.escape(text.strip("\n"), quote=False)
    return re.sub(r"^(error \S+ \S+)", r'<span class="x">\1</span>', text, flags=re.M)


def md_hl(text):
    """Lightweight syntax highlighting for Frisket Strict Semantic Markdown."""
    lines = []
    in_front = False
    for line in text.strip("\n").splitlines():
        esc = html.escape(line, quote=False)
        if line.strip() == "+++":
            in_front = not in_front
            lines.append(f'<span class="k">{esc}</span>')
        elif in_front and "=" in line and not line.lstrip().startswith("#"):
            k, _, v = line.partition("=")
            lines.append(f'<span class="k">{html.escape(k, quote=False)}</span>=<span class="s">{html.escape(v, quote=False)}</span>')
        elif line.startswith("#") or line.startswith(":::") or line.startswith("$$"):
            lines.append(f'<span class="k">{esc}</span>')
        elif line.startswith("|"):
            lines.append(f'<span class="c">{esc}</span>')
        else:
            lines.append(esc)
    return "\n".join(lines)


def doc_items():
    path = SRC / "docs_gallery.toml"
    return tomllib.loads(path.read_text())["item"] if path.is_file() else []


def doc_card(item):
    did = item["id"]
    h = item.get("preview_height", 520)
    links = "".join(
        f'<a class="doc-dl" href="docs/{did}/{did}.{dl["ext"]}">{html.escape(dl["label"])}</a>'
        for dl in item["downloads"]
    )
    src_panels = "".join(
        code(
            f,
            toml_hl(text) if f.endswith(".toml") else md_hl(text),
        )
        for f in item["files"]
        for text in [(SRC / "docs_gallery" / did / f).read_text()]
    )
    cmds = code("Compile it", html.escape("\n".join(item["commands"]), quote=False))
    return f"""<article class="doc-card" data-doc-kind="{item["kind"]}" id="{did}">
<header class="doc-head">
<div><p class="doc-badge">{html.escape(item["badge"])}</p><h2>{html.escape(item["name"])}</h2><p>{html.escape(item["words"])}</p></div>
<div class="doc-actions">{links}</div>
</header>
<div class="doc-frame-wrap"><iframe class="doc-frame" src="docs/{did}/{did}.html" title="{html.escape(item["name"], quote=True)}" style="height:{h}px" loading="lazy"></iframe></div>
<details class="doc-src"><summary>Inspect Strict Semantic Markdown source &amp; commands</summary>
<div class="doc-src-grid">{src_panels}{cmds}</div>
</details>
</article>"""


def docs_gallery():
    items = doc_items()
    kinds = "".join(
        f'<label><input type="radio" name="doc-kind" id="df-{key}"{" checked" if key == "all" else ""}>{text}</label>'
        for key, text in (("all", "All"), ("document", "Documents"), ("deck", "16:9 Slide Decks"))
    )
    cards = "\n".join(map(doc_card, items))
    return f"""<div class="index">
<fieldset class="filters"><legend>Show</legend>{kinds}</fieldset>
<div class="doc-cards">
{cards}
</div>
</div>"""


def expand(body):
    def sub(m):
        kind, _, arg = m.group(1).partition(":")
        if kind == "gallery":
            return gallery()
        if kind == "docs_gallery":
            return docs_gallery()
        if kind == "shot":
            return shot(*arg.split(":"))
        if kind == "toml":
            return toml_hl((SRC / arg).read_text())
        if kind == "md":
            return md_hl((SRC / arg).read_text())
        if kind == "text":
            return text_hl((SRC / arg).read_text())
        if kind == "pixels":
            return pixels(arg)
        raise SystemExit(f"unknown placeholder {m.group(1)}")
    return re.sub(r"\{\{([^}]+)\}\}", sub, body)


SUN = '<svg class="sun" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" aria-hidden="true"><circle cx="8" cy="8" r="3"/><path d="M8 1v1.5M8 13.5V15M1 8h1.5M13.5 8H15M3 3l1.1 1.1M11.9 11.9 13 13M13 3l-1.1 1.1M4.1 11.9 3 13"/></svg>'
MOON = '<svg class="moon" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round" aria-hidden="true"><path d="M13.5 9.5A5.5 5.5 0 0 1 6.5 2.5a5.5 5.5 0 1 0 7 7Z"/></svg>'


def layout(name, meta, body):
    title, desc = html.escape(meta["title"]), html.escape(meta["description"], quote=True)
    url = f"{SITE}/" if name == "index.html" else f"{SITE}/{name}"
    base = f'<base href="{SITE}/">\n' if name == "404.html" else ""
    script = f'<script src="{meta["script"]}" defer></script>\n' if "script" in meta else ""
    if to := meta.get("redirect"):
        url = f"{SITE}/{to}"
        # The script keeps the query and the anchor; the refresh is for a browser without one.
        script = (f'<script>location.replace("{to}" + location.search + location.hash)</script>\n'
                  f'<noscript><meta http-equiv="refresh" content="0; url={to}"></noscript>\n')
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
{base}<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta name="color-scheme" content="light dark">
<link rel="canonical" href="{url}">
<link rel="icon" href="assets/brand/tympan-mark.svg" type="image/svg+xml">
<link rel="preload" href="assets/fonts/SpaceGrotesk.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/fonts/DMSans.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="assets/site.css">
<script src="assets/theme.js"></script>
{script}<meta property="og:type" content="website">
<meta property="og:site_name" content="Tympan">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/og.png">
<meta name="twitter:card" content="summary_large_image">
</head>
<body>
<div class="wrap">
<header class="top">
<a class="brand" href="index.html" aria-label="Tympan &amp; Frisket, home"><img class="light" src="assets/brand/tympan-logo.svg" alt="Tympan" width="141" height="34"><img class="dark" src="assets/brand/tympan-logo-dark.svg" alt="Tympan" width="141" height="34"></a>
<nav aria-label="Sections"><a class="figures" href="gallery.html">Diagrams</a><a class="figures" href="documents.html">Documents &amp; Decks</a><a href="index.html#toolchain">Toolchain</a><a href="index.html#check">The check</a><a href="index.html#kernel">Kernels</a><a class="gh" href="{ORG}">GitHub ↗</a></nav>
<button id="theme" type="button" aria-label="Switch between light and dark">{SUN}{MOON}</button>
</header>
<main>
{expand(body)}
</main>
<footer class="end">
<p class="name">On a hand press, the tympan holds the sheet in exact register and the frisket folds over it to keep margins clean and stray ink off the page.</p>
<div class="row"><span class="grow">Tympan &amp; Frisket are open source under the MIT licence.</span><a href="{REPO}">Tympan</a><a href="{FRISKET_REPO}">Frisket</a><a href="gallery.html">Diagrams</a><a href="documents.html">Documents &amp; Decks</a><a href="assets/fonts/NOTICE.txt">Fonts</a><span>No analytics.</span></div>
</footer>
</div>
</body>
</html>
"""


def build(out):
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    shutil.copytree(SRC / "assets", out / "assets")
    # GitHub Pages reads its custom domain from this file in the published branch.
    (out / "CNAME").write_text(SITE.removeprefix("https://") + "\n")
    missing = [str(path.relative_to(ROOT)) for figure in figures()
               for file in figure["files"] + outputs(figure)
               if not (path := SRC / "gallery" / figure["id"] / file).is_file()]
    if missing:
        raise SystemExit("The gallery lacks:\n" + "\n".join(missing))
    for figure in figures():
        (out / "gallery" / figure["id"]).mkdir(parents=True)
        for file in outputs(figure):
            shutil.copy(SRC / "gallery" / figure["id"] / file, out / "gallery" / figure["id"] / file)
    for item in doc_items():
        did = item["id"]
        (out / "docs" / did).mkdir(parents=True)
        for ext in ("html", "pdf", "docx", "pptx", "typ"):
            src_f = SRC / "docs_gallery" / did / f"{did}.{ext}"
            if src_f.is_file():
                shutil.copy(src_f, out / "docs" / did / f"{did}.{ext}")
    shutil.copytree(SRC / "examples" / "out", out / "examples" / "out", ignore=shutil.ignore_patterns("*.txt"))
    for page in sorted((SRC / "pages").glob("*.html")):
        meta, body = read_page(page)
        (out / page.name).write_text(layout(page.name, meta, body))
    (out / ".nojekyll").touch()
    # The installers of the latest releases, served from the root; byte for byte the releases' own.
    shutil.copy(SRC / "install.sh", out / "install.sh")
    if (SRC / "install-frisket.sh").is_file():
        shutil.copy(SRC / "install-frisket.sh", out / "install-frisket.sh")


def check(out):
    faults = []
    for page in sorted(out.glob("*.html")):
        text = page.read_text()
        budget = GALLERY_BUDGET if page.name == "gallery.html" else (DOCUMENTS_BUDGET if page.name == "documents.html" else HTML_BUDGET)
        if len(text.encode()) > budget:
            faults.append(f"{page.name}: {len(text.encode())} bytes is over the {budget} budget")
        if len(re.findall(r"<h1[ >]", text)) != 1:
            faults.append(f"{page.name}: expected exactly one h1")
        if "{{" in text:
            faults.append(f"{page.name}: leftover placeholder")
        ids = set(re.findall(r'\bid="([^"]+)"', text))
        for attr, target in re.findall(r'\b(href|src)="([^"]+)"', text):
            if target.startswith(("https://github.com/tympan-dev/", SITE)):
                if attr == "src":
                    faults.append(f"{page.name}: remote src {target}")
                continue
            if re.match(r"[a-z]+:", target):
                faults.append(f"{page.name}: third-party reference {target}")
                continue
            path, _, anchor = target.partition("#")
            if path and not (out / path).is_file():
                faults.append(f"{page.name}: broken link {target}")
            if anchor and path in ("", page.name) and anchor not in ids:
                faults.append(f"{page.name}: missing anchor #{anchor}")
            if anchor and path and path != page.name and (out / path).is_file() \
                    and f'id="{anchor}"' not in (out / path).read_text():
                faults.append(f"{page.name}: missing anchor {target}")
        for img in re.findall(r"<img[^>]*>", text):
            if "alt=" not in img:
                faults.append(f"{page.name}: image without alt")
    faults.extend(check_toolchain_consistency(out))
    for fault in faults:
        print("CHECK:", fault)
    return not faults


def check_toolchain_consistency(out):
    """Guard against version and Lean 4 claim count drift across index, documents, gallery, and SVGs (#35)."""
    faults = []
    index_html = (out / "index.html").read_text()
    docs_html = (out / "documents.html").read_text()
    gallery_toml = (SRC / "gallery.toml").read_text()
    tc_toml = (SRC / "gallery" / "toolchain" / "toolchain.toml").read_text()
    tc_data = tomllib.loads(tc_toml)

    m_t = re.search(r"tympan (\d+\.\d+\.\d+)", index_html)
    m_f = re.search(r"frisket (\d+\.\d+\.\d+)", index_html)
    if not (m_t and m_f):
        return ["index.html: could not locate tympan/frisket version tags"]
    t_ver, f_ver = m_t.group(1), m_f.group(1)
    t_minor = ".".join(t_ver.split(".")[:2])
    f_minor = ".".join(f_ver.split(".")[:2])

    m_tc = re.search(r"(\d+) Lean 4 kernel claims", index_html.split("id=\"toolchain\"")[1].split("</article>")[0])
    m_fc = re.search(r"(\d+) Lean 4 kernel claims", index_html.split("id=\"toolchain\"")[1].split("</article>")[1])
    if not (m_tc and m_fc):
        return ["index.html: could not locate per-tool Lean 4 claim counts"]
    t_claims, f_claims = int(m_tc.group(1)), int(m_fc.group(1))
    total_claims = t_claims + f_claims

    expected_checks = [
        ("index.html", index_html, [f"Tympan {t_ver}", f"Frisket {f_ver}", f"Tympan {t_minor} + Frisket {f_minor}",
                                    f"<strong>{total_claims} Lean 4 claims</strong>",
                                    f"({t_claims} in Tympan, {f_claims} in Frisket)",
                                    f"({t_claims} Tympan + {f_claims} Frisket)"]),
        ("documents.html", docs_html, [f"Frisket {f_ver}", f"Tympan {t_ver}", f"{f_claims} Lean 4 kernel claims"]),
        ("gallery.toml", gallery_toml, [f"Tympan {t_minor} ({t_claims} Lean 4 claims)",
                                        f"Frisket {f_minor} ({f_claims} Lean 4 claims)"]),
        ("toolchain.toml", tc_toml, [f"Tympan {t_ver} ({t_claims} Lean 4 kernel claims)",
                                     f"Frisket {f_ver} ({f_claims} Lean 4 kernel claims)",
                                     f'label = "Tympan {t_minor}"', f'label = "Frisket {f_minor}"',
                                     f'footer = "{t_claims} Lean 4 claims', f'footer = "{f_claims} Lean 4 claims']),
    ]
    for label, blob, needles in expected_checks:
        for needle in needles:
            if needle not in blob:
                faults.append(f"{label}: missing expected version/claim text `{needle}`")

    # Ensure rendered toolchain SVGs match toolchain.toml alt text (no stale renders).
    tc_alt = tc_data["figure"]["alt"]
    for theme in ("light", "dark"):
        svg = (SRC / "gallery" / "toolchain" / f"toolchain.{theme}.svg").read_text()
        desc = re.search(r"<desc>(.*?)</desc>", svg, re.S)
        if not desc or html.unescape(desc.group(1)) != tc_alt:
            faults.append(f"toolchain.{theme}.svg: <desc> drifted from toolchain.toml alt (re-render toolchain)")
    return faults


def main():
    build(PUBLIC)
    ok = check(PUBLIC)
    size = len((PUBLIC / "index.html").read_bytes())
    print(f"built public/ ({size} bytes home page); checks {'ok' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
