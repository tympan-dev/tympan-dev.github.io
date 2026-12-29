+++
title = "Order Pipeline v2 Architecture Review"
subtitle = "Event-driven settlement cutting p99 latency from 3.9 s to 280 ms"
kit = "frisket"
kind = "deck"
theme = "light"
slide_size = "gslides"
+++

::: slide cover { template = title, kicker = "Architecture Review", title = "Order Pipeline v2", subtitle = "Event-driven settlement cutting p99 latency by 14x" }
::: notes
Open with the latency chart and remind reviewers why polling stalled at peak volume.
:::
:::

::: slide pillars { template = three-card, title = "Three Design Pillars" }
::: card-grid
::: card { role = blue, title = "Ingest Isolation" }
Validate payloads at the edge with bounded backpressure queues.
:::

::: card { role = iris, title = "Deterministic Ledger" }
Single-writer append log guarantees idempotent settlement replay.
:::

::: card { role = jade, title = "Zero-Drift Audits" }
Every batch emits cryptographic checksums verified offline.
:::
:::

::: notes
Highlight how all three cards share exact Muller-Brockmann harmonized height.
:::
:::

::: slide metrics { template = table, title = "Latency & Throughput Targets" }
| Stage | Baseline | Target | Improvement |
| --- | ---: | ---: | ---: |
| Edge Ingest | 180~ms | 40~ms | 4.5x |
| Queue Dispatch | 620~ms | 55~ms | 11.3x |
| Ledger Commit | 3100~ms | 185~ms | 16.8x |
:::
