+++
title = "Checked Documents & Slides"
subtitle = "Executive dark-mode showcase deck"
kit = "executive"
kind = "deck"
theme = "dark"
slide_size = "gslides"
+++

::: slide hero { template = title, kicker = "Tympan + Frisket", title = "A Toolchain That Says No", subtitle = "Diagrams, documents and decks, checked before they are written" }
:::

::: slide thesis { template = statement, kicker = "Core Principle", title = "Overflow Is an Error, Not a Clipped Slide" }
:::

::: slide proof { template = metrics, title = "What Stands Behind It" }
::: card-grid
::: card { role = blue, metric = "38", title = "Lean 4 Kernel Claims" }
Small yes or no checks and unit laws, proved in Lean over the Rust. The rest is tested.
:::

::: card { role = jade, metric = "0", title = "Panics & Unsafe" }
All 13 library crates locked pure with zero network or runtime dependencies.
:::

::: card { role = iris, metric = "100%", title = "Deterministic Output" }
Byte-identical PDF, DOCX, PPTX, and HTML across native and static musl.
:::
:::
:::

::: slide diagram { template = figure, title = "One Figure, Light or Dark" }
::: figure arch { src = "figures/pipeline.toml", caption = "The same source as the light deck, drawn for a dark slide" }
:::

::: slide matrix { template = grid-2x2, title = "Four Ways Out" }
::: card-grid
::: card { role = blue, title = "Native Vector PDF" }
Subsetted OpenType fonts and exact vector Bezier diagrams via `frisket-export-pdf`.
:::

::: card { role = jade, title = "Google Docs DOCX" }
Explicit kit fonts on every run in `frisket-export-docx` so no other face steps in.
:::

::: card { role = iris, title = "Editable PPTX" }
Pure-Rust DrawingML in exact 1/4 EMU coordinates for Google Slides import.
:::

::: card { role = cyan, title = "Offline MCP Server" }
Stateless JSON-RPC stdio `frisket mcp` lets agents check, fix, and render in-memory.
:::
:::
:::
