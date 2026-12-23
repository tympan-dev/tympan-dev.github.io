#!/usr/bin/env python3
"""Draw the site's design studies.

This is not Tympan. It is a small stand-in written for the website: it reads a figure in the
sketched Tympan source syntax, measures text with the real fonts (HarfBuzz), fits grid tracks
to their content, routes orthogonal edges, places labels above their lines and writes SVG
with outlined text. Every coordinate that carries a rule is a whole pixel at 1x. It exists so
the site can show what the kit and the placement rules look like, and it reports the same
kind of measurements the real checker will.

    .venv/bin/python scripts/study.py            # writes website/figures/*.svg and *.json

Needs fonttools and uharfbuzz (see README).
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
import tomllib
from dataclasses import dataclass, field
from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
FONTS = ROOT / "fonts"
OUT = ROOT / "website" / "figures"

# ---------------------------------------------------------------- the kit

FACES = {
    "sans": ("DMSans[opsz,wght].ttf", {"opsz": 14}),
    "display": ("SpaceGrotesk[wght].ttf", {}),
}
TEXT = {  # role: face, weight, size, tracking (1/1000 em)
    "title": ("display", 700, 22, -10),
    "box": ("sans", 600, 16, 0),
    "note": ("sans", 400, 12.5, 5),
    "group": ("display", 600, 12, 70),
    "edge": ("sans", 500, 13, 5),
}
HUES = {"iris": "#7846ED", "orange": "#F07219", "jade": "#00A887", "blue": "#2470FA", "slate": "#5F6B85"}
THEMES = {
    "light": {"paper": "#FFFFFF", "ink": "#151C34", "group": "#F5F6FA", "group-line": "#D9DCE8",
              "muted": "#5F6B85", "tint": 0.90, "line": 0.0, "text": 0.50},
    "dark": {"paper": "#0E1325", "ink": "#EEF0F8", "group": "#141A30", "group-line": "#2B3352",
             "muted": "#9AA3BC", "tint": 0.84, "line": -0.22, "text": -0.62},
}
PAD_X, PAD_Y = 20, 14          # inside a plain box
MIN_W = 112
GAP_X, GAP_Y = 48, 36          # default gaps; a gap grows to hold a label
GROUP_PAD, GROUP_HEAD = 20, 30
MARGIN = 28
STROKE = 2                     # edges; even, so centred on whole pixels
CORNER = 8
HEAD_L, HEAD_W = 10, 10
LABEL_GAP = 6
LANE = 30


def mix(a: str, b: str, t: float) -> str:
    pa, pb = (int(a[i:i + 2], 16) for i in (1, 3, 5)), (int(b[i:i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(x * (1 - t) + y * t):02X}" for x, y in zip(pa, pb))


def palette(theme: str) -> dict[str, str]:
    t = THEMES[theme]
    out = {k: v for k, v in t.items() if isinstance(v, str)}
    for name, hue in HUES.items():
        line = hue if t["line"] >= 0 else mix(hue, "#FFFFFF", -t["line"])
        out[f"{name}-fill"] = mix(hue, t["paper"], t["tint"])
        out[f"{name}-line"] = line
        out[f"{name}-text"] = mix(hue, t["ink"], abs(t["text"]))
    return out


# ---------------------------------------------------------------- text

class Face:
    def __init__(self, key: str, weight: int):
        file, pins = FACES[key]
        font = TTFont(FONTS / file)
        font = instancer.instantiateVariableFont(font, {"wght": weight, **pins})
        buf = BytesIO()
        font.save(buf)
        self.tt = font
        self.upem = font["head"].unitsPerEm
        self.glyphs = font.getGlyphSet()
        self.order = font.getGlyphOrder()
        self.hb = hb.Font(hb.Face(buf.getvalue()))
        self.key = f"{key}{weight}"
        self.cap = font["OS/2"].sCapHeight
        self.paths: dict[int, str] = {}

    def path(self, gid: int) -> str:
        if gid not in self.paths:
            pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:g}")
            self.glyphs[self.order[gid]].draw(pen)
            self.paths[gid] = pen.getCommands()
        return self.paths[gid]


_faces: dict[tuple[str, int], Face] = {}


@dataclass
class Run:
    role: str
    face: Face
    size: float
    glyphs: list[tuple[int, int]]   # glyph id, x in font units
    width: float                    # advance in px, rounded up to 1/1024

    @property
    def cap(self) -> float:
        return self.face.cap * self.size / self.face.upem


def shape(text: str, role: str) -> Run:
    key, weight, size, tracking = TEXT[role]
    face = _faces.setdefault((key, weight), Face(key, weight))
    buf = hb.Buffer()
    buf.add_str(text.upper() if role == "group" else text)
    buf.guess_segment_properties()
    hb.shape(face.hb, buf, {"kern": True, "liga": True})
    track = tracking * face.upem // 1000
    x, glyphs = 0, []
    for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
        if info.codepoint == 0:
            raise SystemExit(f"missing glyph in {text!r}")
        glyphs.append((info.codepoint, x + pos.x_offset))
        x += pos.x_advance + track
    x -= track
    width = math.ceil(x * size * 1024 / face.upem) / 1024
    return Run(role, face, size, glyphs, width)


# ---------------------------------------------------------------- model

@dataclass
class Box:
    id: str
    label: Run | None = None
    note: Run | None = None
    color: str = "slate"
    areas: list[list[str]] | None = None
    spec: dict = field(default_factory=dict)
    kids: list["Box"] = field(default_factory=list)
    parent: "Box | None" = None
    x: int = 0
    y: int = 0
    w: int = 0
    h: int = 0
    cols: list[int] = field(default_factory=list)
    rows: list[int] = field(default_factory=list)
    cgap: list[int] = field(default_factory=list)
    rgap: list[int] = field(default_factory=list)
    cells: dict = field(default_factory=dict)
    lanes: dict = field(default_factory=dict)

    @property
    def group(self) -> bool:
        return self.areas is not None

    def port(self, side: str, shift: int = 0) -> tuple[int, int]:
        cx, cy = self.x + self.w // 2, self.y + self.h // 2
        return {"n": (cx + shift, self.y), "s": (cx + shift, self.y + self.h),
                "w": (self.x, cy + shift), "e": (self.x + self.w, cy + shift)}[side]


def even(v: float) -> int:
    n = math.ceil(v)
    return n + (n & 1)


def parse_areas(text: str) -> list[list[str]]:
    rows = [line.split() for line in text.strip().splitlines()]
    if len({len(r) for r in rows}) != 1:
        raise SystemExit("areas: rows differ in length")
    return rows


def span(areas, name):
    cells = [(r, c) for r, row in enumerate(areas) for c, n in enumerate(row) if n == name]
    r0, r1 = min(r for r, _ in cells), max(r for r, _ in cells)
    c0, c1 = min(c for _, c in cells), max(c for _, c in cells)
    if len(cells) != (r1 - r0 + 1) * (c1 - c0 + 1):
        raise SystemExit(f"areas: {name} is not a rectangle")
    return r0, r1, c0, c1


class Figure:
    def __init__(self, src: dict):
        self.src = src
        fig = src["figure"]
        self.boxes: dict[str, Box] = {}
        for id_, spec in src.get("box", {}).items():
            self.boxes[id_] = Box(
                id_, shape(spec["label"], "group" if "areas" in spec else "box") if "label" in spec else None,
                shape(spec["note"], "note") if "note" in spec else None, spec.get("color", "slate"),
                parse_areas(spec["areas"]) if "areas" in spec else None, spec)
        self.root = Box("figure", None, None, "slate", parse_areas(fig["areas"]), fig)
        self.title = shape(fig["title"], "title") if fig.get("show_title", True) and "title" in fig else None
        self.edges = [dict(e, n=i) for i, e in enumerate(src.get("edge", []))]
        for e in self.edges:
            e["run"] = shape(e["label"], "edge") if "label" in e else None
        self._link(self.root)
        self._size(self.root)
        top = MARGIN + (self.title.size + 22 if self.title else 0)
        self._place(self.root, MARGIN, round(top))
        self.width = self.root.w + 2 * MARGIN
        self.height = round(top) + self.root.h + MARGIN
        self.findings: list[dict] = []
        self.routes = [self._route(e) for e in self.edges]

    # -- grid
    def _link(self, g: Box):
        for name in dict.fromkeys(n for row in g.areas for n in row if n != "."):
            kid = self.boxes[name]
            kid.parent = g
            g.kids.append(kid)
            g.cells[name] = span(g.areas, name)
            if kid.group:
                self._link(kid)

    def _depth(self, b: Box) -> int:
        return 0 if b.parent is None else 1 + self._depth(b.parent)

    def _size(self, g: Box):
        for k in g.kids:
            if k.group:
                self._size(k)
            else:
                text_w = max([r.width for r in (k.label, k.note) if r] or [0])
                k.w = max(even(text_w + 2 * PAD_X), k.spec.get("min_width", MIN_W))
                k.h = 2 * PAD_Y + 22 + (18 if k.note else 0)
                k.w = k.spec.get("width", k.w)
        nr, nc = len(g.areas), len(g.areas[0])
        g.cols, g.rows = [0] * nc, [0] * nr
        for k in g.kids:                      # tracks fit their content
            r0, r1, c0, c1 = g.cells[k.id]
            if c0 == c1:
                g.cols[c0] = max(g.cols[c0], k.w)
            if r0 == r1:
                g.rows[r0] = max(g.rows[r0], k.h)
        for i, v in enumerate(g.spec.get("columns", [])):
            if v != "fit":
                g.cols[i] = v
        g.cgap = [g.spec.get("gap", GAP_X)] * (nc - 1)
        g.rgap = [g.spec.get("gap", GAP_Y)] * (nr - 1)
        for e in self.edges:                  # a gap grows to hold the label that crosses it
            a, b = self.boxes[e["from"]], self.boxes[e["to"]]
            if e["run"] and a.parent is g and b.parent is g and "lane" not in e:
                ca, cb = g.cells[a.id], g.cells[b.id]
                if abs(ca[2] - cb[3]) == 1 or abs(cb[2] - ca[3]) == 1:
                    i = min(ca[3], cb[3])
                    g.cgap[i] = max(g.cgap[i], even(e["run"].width + 2 * 12 + HEAD_L))
        for i, v in enumerate(g.spec.get("column_gap", [])):
            if v != "fit":
                g.cgap[i] = v
        for k in g.kids:                      # a spanning box may need more than its tracks give
            r0, r1, c0, c1 = g.cells[k.id]
            have = sum(g.cols[c0:c1 + 1]) + sum(g.cgap[c0:c1])
            if k.w > have:
                g.cols[c1] += k.w - have
            have = sum(g.rows[r0:r1 + 1]) + sum(g.rgap[r0:r1])
            if k.h > have:                    # shared evenly, so the rows stay balanced
                extra, m = k.h - have, r1 - r0 + 1
                for r in range(r0, r1 + 1):
                    g.rows[r] += extra // m + (1 if r - r0 < extra % m else 0)
        lanes = {"above": 0, "below": 0}
        for e in self.edges:
            if e.get("lane") in lanes and self._common(e) is g:
                e["lane_index"] = lanes[e["lane"]]
                lanes[e["lane"]] += 1
        g.lanes = {k: (v * LANE + 14 if v else 0) for k, v in lanes.items()}
        pad = GROUP_PAD if g.parent or g.label else 0
        head = GROUP_HEAD if g.label else pad
        g.w = sum(g.cols) + sum(g.cgap) + 2 * pad
        g.h = sum(g.rows) + sum(g.rgap) + head + pad + g.lanes["above"] + g.lanes["below"]

    def _place(self, g: Box, x: int, y: int):
        g.x, g.y = x, y
        pad = GROUP_PAD if g.parent or g.label else 0
        head = (GROUP_HEAD if g.label else pad) + g.lanes["above"]
        xs = [x + pad + sum(g.cols[:i]) + sum(g.cgap[:i]) for i in range(len(g.cols))]
        ys = [y + head + sum(g.rows[:i]) + sum(g.rgap[:i]) for i in range(len(g.rows))]
        g.grid = (xs, ys)
        for k in g.kids:
            r0, r1, c0, c1 = g.cells[k.id]
            cw = xs[c1] + g.cols[c1] - xs[c0]
            ch = ys[r1] + g.rows[r1] - ys[r0]
            if k.group:
                self._place(k, xs[c0] + (cw - k.w) // 2, ys[r0] + (ch - k.h) // 2)
                continue
            k.x, k.w = xs[c0], cw                         # a box fills its column
            k.y = ys[r0] + (ch - k.h) // 2                # and keeps its own height

    # -- routes
    def _common(self, e) -> Box:
        chain = []
        b = self.boxes[e["from"]].parent
        while b:
            chain.append(b)
            b = b.parent
        b = self.boxes[e["to"]].parent
        while b not in chain:
            b = b.parent
        return b

    def _route(self, e) -> dict:
        a, b = self.boxes[e["from"]], self.boxes[e["to"]]

        def side(key, default):
            s, _, shift = e.get(key, default).partition(":")
            return s, int(shift or 0)

        lane = e.get("lane")
        if lane in ("above", "below"):
            g = self._common(e)
            s = "s" if lane == "below" else "n"
            (fs, fshift), (ts, tshift) = side("from_port", s), side("to_port", s)
            p, q = a.port(fs, fshift), b.port(ts, tshift)
            pad = GROUP_PAD if g.parent or g.label else 0
            k = e["lane_index"]
            y = (g.y + g.h - pad - g.lanes["below"] + 14 + LANE * k + 16 if lane == "below"
                 else g.y + (GROUP_HEAD if g.label else pad) + g.lanes["above"] - 14 - LANE * k - 16)
            pts = [p, (p[0], y), (q[0], y), q]
        elif "via" in e:
            (fs, fshift), (ts, tshift) = side("from_port", "e"), side("to_port", "w")
            pts = [a.port(fs, fshift), *[tuple(v) for v in e["via"]], b.port(ts, tshift)]
        else:
            if b.x >= a.x + a.w:
                d = ("e", "w")
            elif a.x >= b.x + b.w:
                d = ("w", "e")
            elif b.y >= a.y + a.h:
                d = ("s", "n")
            else:
                d = ("n", "s")
            (fs, fshift), (ts, tshift) = side("from_port", d[0]), side("to_port", d[1])
            p, q = a.port(fs, fshift), b.port(ts, tshift)
            if fs in "ew" and ts in "ew":
                lo, hi = max(a.y, b.y) + 10, min(a.y + a.h, b.y + b.h) - 10
                if "from_port" not in e and "to_port" not in e and lo <= hi:
                    y = min(max(p[1], lo), hi)       # facing sides overlap: a straight line
                    pts = [(p[0], y), (q[0], y)]
                elif p[1] == q[1]:
                    pts = [p, q]
                else:
                    mid = e.get("bend", (p[0] + q[0]) // 2)
                    pts = [p, (mid, p[1]), (mid, q[1]), q]
            elif fs in "ns" and ts in "ns":
                lo, hi = max(a.x, b.x) + 10, min(a.x + a.w, b.x + b.w) - 10
                if "from_port" not in e and "to_port" not in e and lo <= hi:
                    x = min(max(p[0], lo), hi)
                    pts = [(x, p[1]), (x, q[1])]
                elif p[0] == q[0]:
                    pts = [p, q]
                else:
                    mid = e.get("bend", (p[1] + q[1]) // 2)
                    pts = [p, (p[0], mid), (q[0], mid), q]
            elif fs in "ew":
                pts = [p, (q[0], p[1]), q]
            else:
                pts = [p, (p[0], q[1]), q]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 != x1 and y0 != y1:
                raise SystemExit(f"edge[{e['n']}] is not orthogonal: {pts}")
        route = {"edge": e, "pts": pts, "color": e.get("color", b.color if not b.group else a.color)}
        if e["run"]:
            route["label"] = self._label(e, pts)
        return route

    def _label(self, e, pts) -> dict:
        run = e["run"]
        segs = list(zip(pts, pts[1:]))
        horiz = [s for s in segs if s[0][1] == s[1][1]]
        if "label_at" in e:
            seg = segs[e["label_at"]]
        elif horiz:
            seg = max(horiz, key=lambda s: abs(s[1][0] - s[0][0]))
        else:
            seg = max(segs, key=lambda s: abs(s[1][1] - s[0][1]))
        (x0, y0), (x1, y1) = seg
        last = seg == segs[-1]
        dx, dy = e.get("label_offset", [0, 0])
        if y0 == y1:
            lo, hi = min(x0, x1), max(x0, x1)
            room = hi - lo - (HEAD_L if last else 0) - 2 * 8       # the slot the label must fit
            cx = (lo + hi) / 2 - (HEAD_L / 2 if last and x1 > x0 else -HEAD_L / 2 if last else 0)
            x = cx - run.width / 2 + dx
            base = y0 - STROKE // 2 - LABEL_GAP + dy
            if run.width > room and "label_offset" not in e:
                self.findings.append({
                    "code": "G004", "slug": "label-overflow", "severity": "error",
                    "message": f"The label of edge[{e['n']}] is {run.width - room:g} units wider than the room on its line.",
                    "subjects": [{"id": f"edge[{e['n']}]", "path": f"edge[{e['n']}].label"}],
                    "measurements": {"ink_width": run.width, "slot_width": room, "overflow_x": run.width - room},
                    "slot": [lo + 8, base - 14, room, 18]})
        else:
            x = x0 + STROKE // 2 + LABEL_GAP + 2 + dx
            base = (y0 + y1) / 2 + run.cap / 2 + dy
        return {"x": x, "base": base, "run": run}


# ---------------------------------------------------------------- drawing

def n(v: float) -> str:
    return f"{round(v * 1024) / 1024:g}"


class Svg:
    def __init__(self, fig: Figure, name: str, theme: str | None):
        self.fig, self.theme = fig, theme
        self.pal = palette(theme) if theme else None
        self.ns = "t" + hashlib.sha256(name.encode()).hexdigest()[:5]
        self.defs: dict[str, str] = {}
        self.out: list[str] = []

    def c(self, prop: str, key: str) -> str:
        return f'{prop}="{self.pal[key]}"' if self.pal else f'style="{prop}:var(--k-{key})"'

    def text(self, run: Run, x: float, base: float, color: str):
        ids = []
        for gid, gx in run.glyphs:
            path = run.face.path(gid)
            if not path:
                continue
            key = f"{self.ns}-{run.face.key}-{gid}"
            self.defs[key] = path
            ids.append(f'<use href="#{key}" x="{gx}"/>')
        s = run.size / run.face.upem
        self.out.append(f'<g transform="translate({n(x)} {n(base)}) scale({s:.6g} -{s:.6g})" {self.c("fill", color)}>{"".join(ids)}</g>')

    def box(self, b: Box):
        if b.group:
            if b.parent:
                self.out.append(f'<rect x="{b.x}" y="{b.y}" width="{b.w}" height="{b.h}" rx="12" {self.c("fill", "group")}/>')
                self.out.append(f'<rect x="{b.x + .5}" y="{b.y + .5}" width="{b.w - 1}" height="{b.h - 1}" rx="11.5" fill="none" stroke-width="1" {self.c("stroke", "group-line")}/>')
                if b.label:
                    self.text(b.label, b.x + GROUP_PAD, b.y + 21, "muted")
            for k in b.kids:
                self.box(k)
            return
        self.out.append(f'<rect x="{b.x}" y="{b.y}" width="{b.w}" height="{b.h}" rx="9" {self.c("fill", b.color + "-fill")}/>')
        self.out.append(f'<rect x="{b.x + .5}" y="{b.y + .5}" width="{b.w - 1}" height="{b.h - 1}" rx="8.5" fill="none" stroke-width="1" {self.c("stroke", b.color + "-line")}/>')
        cx = b.x + b.w / 2
        if b.note:
            self.text(b.label, cx - b.label.width / 2, b.y + PAD_Y + 16, b.color + "-text")
            self.text(b.note, cx - b.note.width / 2, b.y + PAD_Y + 34, "muted")
        else:
            self.text(b.label, cx - b.label.width / 2, b.y + b.h / 2 + b.label.cap / 2, b.color + "-text")

    def route(self, r: dict):
        pts = [list(p) for p in r["pts"]]
        (px, py), (qx, qy) = pts[-2], pts[-1]
        ux, uy = (qx > px) - (qx < px), (qy > py) - (qy < py)
        tip = (qx, qy)
        pts[-1] = [qx - ux * (HEAD_L - 1), qy - uy * (HEAD_L - 1)]
        d = f"M{pts[0][0]} {pts[0][1]}"
        for i in range(1, len(pts) - 1):
            (ax, ay), (bx, by), (cx, cy) = pts[i - 1], pts[i], pts[i + 1]
            r_ = min(CORNER, (abs(bx - ax) + abs(by - ay)) // 2, (abs(cx - bx) + abs(cy - by)) // 2)
            sx, sy = (bx > ax) - (bx < ax), (by > ay) - (by < ay)
            tx, ty = (cx > bx) - (cx < bx), (cy > by) - (cy < by)
            d += f"L{bx - sx * r_} {by - sy * r_}Q{bx} {by} {bx + tx * r_} {by + ty * r_}"
        d += f"L{pts[-1][0]} {pts[-1][1]}"
        col = r["color"] + "-line"
        self.out.append(f'<path d="{d}" fill="none" stroke-width="{STROKE}" {self.c("stroke", col)}/>')
        bx, by = tip[0] - ux * HEAD_L, tip[1] - uy * HEAD_L
        h = HEAD_W / 2
        nx, ny = -uy, ux
        head = (f"M{tip[0]} {tip[1]}L{bx + nx * h} {by + ny * h}L{bx + ux * 2.5} {by + uy * 2.5}L{bx - nx * h} {by - ny * h}Z")
        self.out.append(f'<path d="{head}" {self.c("fill", col)}/>')
        if "label" in r:
            lab = r["label"]
            self.text(lab["run"], lab["x"], lab["base"], r["color"] + "-text")

    def render(self, marks: bool = False) -> str:
        f = self.fig
        if f.title:
            self.text(f.title, MARGIN, MARGIN + 17, "ink")
        self.box(f.root)
        for r in f.routes:
            self.route(r)
        if marks:
            for d in f.findings:
                x, y, w, h = d["slot"]
                self.out.append(f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}" fill="none" stroke="#E5484D" stroke-width="1" stroke-dasharray="3 3"/>')
        defs = "".join(f'<path id="{k}" d="{v}"/>' for k, v in sorted(self.defs.items()))
        title = f.src["figure"].get("title", "")
        alt = f.src["figure"].get("alt", "")
        bg = f'<rect width="{f.width}" height="{f.height}" {self.c("fill", "paper")}/>' if self.pal else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {f.width} {f.height}" width="{f.width}" height="{f.height}" role="img" aria-labelledby="{self.ns}-t {self.ns}-d">'
                f'<title id="{self.ns}-t">{esc(title)}</title><desc id="{self.ns}-d">{esc(alt)}</desc><defs>{defs}</defs>{bg}{"".join(self.out)}</svg>\n')


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def css_vars() -> str:
    def block(theme):
        return "".join(f"--k-{k}:{v};" for k, v in sorted(palette(theme).items()))
    return (f":root{{{block('light')}}}\n"
            f"@media (prefers-color-scheme:dark){{:root:not([data-theme=light]){{{block('dark')}}}}}\n"
            f":root[data-theme=dark]{{{block('dark')}}}\n")


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for path in sorted((ROOT / "website" / "studies").glob("*.toml")):
        src = tomllib.loads(path.read_text())
        fig = Figure(src)
        name = path.stem
        marks = bool(src["figure"].get("expect_findings"))
        if bool(fig.findings) != marks:
            raise SystemExit(f"{name}: findings {fig.findings}")
        (OUT / f"{name}.svg").write_text(Svg(fig, name, None).render(marks))
        for theme in ("light", "dark"):
            (OUT / f"{name}.{theme}.svg").write_text(Svg(fig, name, theme).render(marks))
        report = {"schema": "tympan.report/v1", "ok": not fig.findings, "figure": path.name,
                  "canvas": {"width": fig.width, "height": fig.height},
                  "diagnostics": [{k: v for k, v in d.items() if k != "slot"} for d in fig.findings]}
        (OUT / f"{name}.json").write_text(json.dumps(report, indent=2) + "\n")
        print(f"{name}: {fig.width}x{fig.height} findings={len(fig.findings)}")
    (OUT / "kit.css").write_text(css_vars())
    return 0


if __name__ == "__main__":
    sys.exit(main())
