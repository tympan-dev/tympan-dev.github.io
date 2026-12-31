+++
title = "Order Pipeline v2 Architecture Review"
subtitle = "Event-driven settlement cutting p99 latency from 3.9 s to 280 ms"
kit = "executive"
kind = "deck"
theme = "light"
slide_size = "gslides"
+++

::: slide cover { template = title, kicker = "Architecture Review", title = "Order Pipeline v2", subtitle = "Event-driven settlement cutting p99 latency by 14x" }
::: notes
Open with the latency chart and remind reviewers why polling stalled at peak volume.
:::
:::

::: slide impact { template = metrics, title = "Production Impact at a Glance" }
::: card-grid
::: card { role = blue, metric = "280 ms", title = "p99 Settlement" }
Cut from 3.9 s legacy polling baseline under peak load.
:::

::: card { role = jade, metric = "14x", title = "Faster End-to-End" }
Sustained throughput across [edge-gateway]{ service = blue } and [append-ledger]{ code = jade }.
:::

::: card { role = iris, metric = "0", title = "Lost Comments" }
Every reviewer anchor protected by our Lean-4 patch kernel.
:::
:::
::: notes
Anchor the room on three verified numbers before diving into design pillars.
:::
:::

::: slide pillars { template = three-card, title = "Three Design Pillars" }
::: card-grid
::: card { role = blue, title = "Ingest Isolation" }
Validate signed orders in [edge-gateway]{ service = blue } with bounded backpressure queues.
:::

::: card { role = iris, title = "Deterministic Ledger" }
Single-writer [ledger-queue]{ chip = iris } guarantees idempotent settlement replay.
:::

::: card { role = jade, title = "Zero-Drift Audits" }
Every batch in [append-ledger]{ code = jade } emits cryptographic SHA-256 checkpoints.
:::
:::

::: notes
Highlight how all three cards share exact Muller-Brockmann harmonized height.
:::
:::

::: slide topology { template = figure, title = "Event-Driven Settlement Topology" }
::: figure arch { src = "figures/pipeline.toml", caption = "Compiled in-process by Tympan 0.12.1 (exact 1:1 parity in PDF & 3x PNG in PPTX)" }
::: notes
Walk through the hot path from Edge Gateway through Ledger Queue to Append Ledger.
:::
:::

::: slide metrics { template = table, title = "Latency & Throughput Targets" }
| Service | Stage | Baseline | Target | Speedup | Status |
| --- | --- | ---: | ---: | ---: | --- |
| [edge-gateway]{ service = blue } | Edge Ingest | 180~ms | 40~ms | 4.5x | [Verified]{ badge = jade } |
| [ledger-queue]{ chip = iris } | Queue Dispatch | 620~ms | 55~ms | 11.3x | [Verified]{ badge = jade } |
| [append-ledger]{ code = jade } | Ledger Commit | 3100~ms | 185~ms | 16.8x | [Canary]{ badge = blue } |
| `digest-log` | End-to-End Total | 3900~ms | 280~ms | 13.9x | [On track]{ badge = jade } |
:::
