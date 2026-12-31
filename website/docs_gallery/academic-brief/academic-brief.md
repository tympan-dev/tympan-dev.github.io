+++
title = "Exact Integer Calculi for Proof-Carrying Document Typesetting"
subtitle = "Two-column academic typesetting over Boxes-and-Glue and Integer Grid algebra"
kit = "editorial"
page = "letter"
kind = "paper"
columns = 2

[meta]
author = "Tympan & Frisket Authors"
date = "2026-12-29"

[cite]
knuth1981 = "Donald E. Knuth and Michael F. Plass, Breaking Paragraphs into Lines, Software: Practice and Experience, 1981."
muller1981 = "Josef Müller-Brockmann, Grid Systems in Graphic Design, Niggli Verlag, 1981."
+++

# Abstract {#abstract}

Modern agent-generated technical documents routinely fail silently: labels clip inside narrow
columns, tables overrun margins, and re-importing a revised document destroys reviewer comment
anchors. Frisket resolves these failures by pairing a Turing-incomplete Strict Semantic Markdown
grammar with a small kernel of page, slide and patch checks proved in Lean 4 @cite:knuth1981.

# The Shared Integer Unit Law {#units}

Every backend in the Tympan + Frisket press—vector PDF, outlined SVG, OOXML `.pptx`, Google Docs,
and Google Slides—operates over one exact integer sub-unit: `1 in = 3,657,600 sub = 914,400 EMU`.
Because every metric, millimeter, point, pixel, and EMU is an exact integer multiple of `sub`,
layout calculations require zero floating-point arithmetic.

$$ {#eq:badness}
B(r) = floor(100 * |r|^3) + p^2
$$

As shown in @eq:badness, Knuth–Plass line-break badness and penalty pagination evaluate in exact
integer arithmetic with deterministic tie-breaking across every host platform @cite:muller1981.

# Certified Kernel Invariants {#kernel}

Before any PDF page or `.pptx` slide is emitted, `frisket-kernel` certifies:

- Every line width stays strictly within the column measure (`line_fits_measure`).
- Every block rectangle lies inside the safe page content box (`box_in_content`).
- No two blocks or slide slots overlap (`rects_disjoint`, `slide_rects_disjoint`).
- Every live Google Docs UTF-16 edit preserves anchored reviewer comments (`comment_anchor_survives`).

"Typography is a two-dimensional architecture, based on experience and imagination, and guided by
rules and readability." Optical margin protrusion aligns opening punctuation cleanly along the
left column axis without distorting body measure.
