+++
title = "Formally Verified Documents & Slides"
subtitle = "Executive dark-mode showcase deck"
kit = "frisket"
kind = "deck"
theme = "dark"
slide_size = "gslides"
+++

::: slide hero { template = title, kicker = "Tympan + Frisket", title = "Proof-Carrying Editorial Toolchain", subtitle = "Zero-clipping 16:9 decks with APCA-verified dark contrast" }
:::

::: slide thesis { template = statement, kicker = "Core Principle", title = "Overflow Is a Compile Error, Never Silent Clipping" }
:::

::: slide matrix { template = grid-2x2, title = "Four Verified Backends" }
::: card-grid
::: card { role = blue, title = "Native Vector PDF" }
Subsetted OpenType fonts and exact vector Bezier diagrams.
:::

::: card { role = jade, title = "Editable PPTX" }
Pure-Rust DrawingML in exact 1/4 EMU coordinates for Slides import.
:::

::: card { role = iris, title = "Comment-Safe Docs" }
Sub-paragraph UTF-16 diffs preserve every reviewer thread.
:::

::: card { role = cyan, title = "HTML Diff Workbench" }
Per-hunk rich clipboard copy calibrated for enterprise Docs.
:::
:::
:::
