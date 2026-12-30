+++
title = "Formally Verified Documents & Slides"
subtitle = "Executive dark-mode showcase deck"
kit = "executive"
kind = "deck"
theme = "dark"
slide_size = "gslides"
+++

::: slide hero { template = title, kicker = "Tympan + Frisket", title = "Proof-Carrying Editorial Toolchain", subtitle = "Zero-clipping 16:9 decks with APCA-verified dark contrast" }
:::

::: slide thesis { template = statement, kicker = "Core Principle", title = "Overflow Is a Compile Error, Never Silent Clipping" }
:::

::: slide proof { template = metrics, title = "Verified by Construction" }
::: card-grid
::: card { role = blue, metric = "32 / 32", title = "Lean 4 Kernel Claims" }
Every page bound, figure aspect law, and UTF-16 patch proved over Rust.
:::

::: card { role = jade, metric = "0", title = "Panics & Unsafe" }
All 13 library crates locked pure with zero network or runtime dependencies.
:::

::: card { role = iris, metric = "100%", title = "Deterministic Output" }
Byte-identical PDF, DOCX, PPTX, and HTML across native and static musl.
:::
:::
:::

::: slide diagram { template = figure, title = "Dark-Theme Tympan Diagram Parity" }
::: figure arch { src = "figures/pipeline.toml", caption = "Automatically compiled in Tympan dark theme to match APCA charcoal slide canvas" }
:::

::: slide matrix { template = grid-2x2, title = "Four Verified Backends" }
::: card-grid
::: card { role = blue, title = "Native Vector PDF" }
Subsetted OpenType fonts and exact vector Bezier diagrams via `frisket-export-pdf`.
:::

::: card { role = jade, title = "Google Docs DOCX" }
Explicit kit fonts on every run in `frisket-export-docx` with zero Arial fallback.
:::

::: card { role = iris, title = "Editable PPTX" }
Pure-Rust DrawingML in exact 1/4 EMU coordinates for Google Slides import.
:::

::: card { role = cyan, title = "Offline MCP Server" }
Stateless JSON-RPC stdio `frisket mcp` lets agents check, fix, and render in-memory.
:::
:::
:::
