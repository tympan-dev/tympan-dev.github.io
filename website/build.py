#!/usr/bin/env python3
"""Render the static site into public/ (stdlib only), then check it.

    python3 website/build.py            # build + check
    python3 -m http.server 8000 --bind 127.0.0.1 --directory public

Pages are website/pages/*.html: `key: value` header lines, a blank line, then the body.
The body may use {{shot:DIR:NAME}} (the light and dark SVG of a figure), {{show:NAME:SENTENCE}}
(a showcase figure with its source), {{toml:FILE}}, {{text:FILE}} and {{pixels:KIND}}. Every
figure was drawn by Tympan; scripts/showcase.py brings them up to date.

Checks: internal links and anchors resolve, one h1 per page, no third-party requests,
a size budget, and no leftover placeholders.
"""
import html, re, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "website"
PUBLIC = ROOT / "public"
SITE = "https://tympan-dev.github.io"
REPO = "https://github.com/tympan-dev/tympan"
HTML_BUDGET = 100_000   # bytes


def read_page(path):
    head, _, body = path.read_text().partition("\n\n")
    return dict(line.split(": ", 1) for line in head.splitlines()), body


def toml_hl(text):
    out = []
    for line in html.escape(text.strip("\n"), quote=False).splitlines():
        if re.match(r"\[\[?[^\]]+\]\]?$", line):
            line = f'<span class="k">{line}</span>'
        elif (m := re.match(r'(\w+)( = )(.*)$', line)):
            value = m.group(3)
            if value.startswith('"'):
                value = f'<span class="s">{value}</span>'
            line = f'{m.group(1)}{m.group(2)}{value}'
        elif line == '"""':
            line = f'<span class="s">{line}</span>'
        out.append(line)
    return "\n".join(out)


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


def shot(directory, name):
    """A figure Tympan drew, light and dark, each a link to itself at full size."""
    images = []
    for theme in ("light", "dark"):
        file = f"{directory}/{name}.{theme}.svg"
        svg = (SRC / file).read_text()
        width, height = map(int, re.search(r'width="(\d+)" height="(\d+)"', svg[:300]).groups())
        alt = html.escape(html.unescape(re.search(r"<desc>(.*?)</desc>", svg, re.S).group(1)), quote=True)
        # On a narrow screen a wide figure keeps a size at which it can be read, and its card scrolls.
        least = f' style="min-width:{max(640, round(width * 0.7))}px"' if width > 640 else ""
        images.append(f'<a class="{theme}" href="{file}"><img src="{file}" alt="{alt}" width="{width}" '
                      f'height="{height}"{least} loading="lazy"></a>')
    return f'<div class="shot">{"".join(images)}</div>'


def show(name, sentence):
    """One showcase figure with its sentence and its source."""
    links = "".join(f'<a class="{theme}" href="showcase/{name}.{theme}.svg">Open full size</a>'
                    for theme in ("light", "dark"))
    source = toml_hl((SRC / "showcase" / f"{name}.toml").read_text())
    return f"""<figure class="show" id="{name}">
{shot("showcase", name)}
<figcaption><p>{sentence}</p>{links}</figcaption>
<details><summary>Source: {name}.toml</summary><div class="code"><pre>{source}</pre></div></details>
</figure>"""


def text_hl(text):
    """A report as `--format text` prints it, its codes marked."""
    text = html.escape(text.strip("\n"), quote=False)
    return re.sub(r"^(error \S+ \S+)", r'<span class="x">\1</span>', text, flags=re.M)


def expand(body):
    def sub(m):
        kind, _, arg = m.group(1).partition(":")
        if kind == "show":
            return show(*arg.split(":", 1))
        if kind == "shot":
            return shot(*arg.split(":"))
        if kind == "toml":
            return toml_hl((SRC / arg).read_text())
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
<meta property="og:type" content="website">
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
<a class="brand" href="index.html" aria-label="Tympan, home"><img class="light" src="assets/brand/tympan-logo.svg" alt="Tympan" width="141" height="34"><img class="dark" src="assets/brand/tympan-logo-dark.svg" alt="Tympan" width="141" height="34"></a>
<nav aria-label="Sections"><a class="figures" href="showcase.html">Figures</a><a href="index.html#source">Source</a><a href="index.html#how">How it works</a><a href="index.html#check">The check</a><a href="index.html#pixel">Pixels</a><a class="gh" href="{REPO}">GitHub ↗</a></nav>
<button id="theme" type="button" aria-label="Switch between light and dark">{SUN}{MOON}</button>
</header>
<main>
{expand(body)}
</main>
<footer class="end">
<p class="name">A tympan is the frame on a hand press that holds the sheet exactly in place for the impression.</p>
<div class="row"><span class="grow">Tympan is open source under the MIT licence.</span><a href="{REPO}">Source</a><a href="{REPO}/tree/main/docs/rfcs">Design</a><a href="{REPO}/milestones">Milestones</a><a href="assets/fonts/NOTICE.txt">Fonts</a><span>No analytics.</span></div>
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
    shutil.copytree(SRC / "showcase", out / "showcase", ignore=shutil.ignore_patterns("*.toml"))
    shutil.copytree(SRC / "examples" / "out", out / "examples" / "out", ignore=shutil.ignore_patterns("*.txt"))
    for page in sorted((SRC / "pages").glob("*.html")):
        meta, body = read_page(page)
        (out / page.name).write_text(layout(page.name, meta, body))
    (out / ".nojekyll").touch()


def check(out):
    faults = []
    for page in sorted(out.glob("*.html")):
        text = page.read_text()
        if len(text.encode()) > HTML_BUDGET:
            faults.append(f"{page.name}: {len(text.encode())} bytes is over the {HTML_BUDGET} budget")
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
    for fault in faults:
        print("CHECK:", fault)
    return not faults


def main():
    build(PUBLIC)
    ok = check(PUBLIC)
    size = len((PUBLIC / "index.html").read_bytes())
    print(f"built public/ ({size} bytes home page); checks {'ok' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
