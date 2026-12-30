+++
title = "Order Pipeline v2"
subtitle = "Cut p99 settlement latency from 3.9 s to 280 ms"
kit = "editorial"
page = "letter"
kind = "rfc"
+++

# Summary {#summary}

Replaces polling settlement with a bounded ledger queue. See @fig:pipeline.

::: callout { role = decision, title = "Decision" }
Reversible per-tenant rollout with [Accepted]{ badge = jade } sign-off.
:::

::: figure pipeline { src = "figures/pipeline.toml", caption = "Vector Tympan 0.12 figure" }

| Stage | Baseline | Target |
| --- | ---: | ---: |
| Edge Ingest | 180~ms | 40~ms |
| Ledger Commit | 3100~ms | 185~ms |
