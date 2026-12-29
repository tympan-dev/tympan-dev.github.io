+++
title = "Order Pipeline v2 Architecture RFC"
subtitle = "Cut p99 settlement latency from 3.9 s to 280 ms with zero lost reviewer comments"
kit = "editorial"
page = "letter"
kind = "rfc"

[meta]
author = "Tympan Press Engineering"
status = "Accepted"
date = "2026-12-29"
+++

# Executive Summary {#summary}

This RFC replaces the legacy polling settlement worker with a bounded, event-driven ledger queue.
See @sec:architecture and @fig:pipeline for the full flow and 40~ms edge ingest budget.

::: callout { role = decision, title = "Architecture Decision" }
Rollout is reversible per tenant with zero schema-breaking changes and [Accepted]{ badge = jade }
sign-off from storage, payments, and reliability owners.
:::

# System Architecture {#architecture}

The diagram below is compiled directly in-process by Tympan `v0.10.0` and embedded as exact vector
Bézier paths in PDF (and 3x rasterized PNG in HTML and `.pptx`):

::: figure pipeline { src = "figures/pipeline.toml", caption = "End-to-end event-driven order pipeline compiled in-process by Tympan 0.10.0" }

Every edge label, box margin, and contrast ratio is certified before Frisket writes a single byte.
If a diagram fails a geometry check, Frisket surfaces the exact Tympan diagnostic under `F003`.

## Latency & Throughput Targets {#targets}

| Stage | Baseline p99 | Target p99 | Speedup | Status |
| --- | ---: | ---: | ---: | --- |
| Edge Ingest | 180~ms | 40~ms | 4.5x | [Verified]{ badge = jade } |
| Queue Dispatch | 620~ms | 55~ms | 11.3x | [Verified]{ badge = jade } |
| Ledger Commit | 3100~ms | 185~ms | 16.8x | [Canary]{ badge = blue } |
| End-to-End Total | 3900~ms | 280~ms | 13.9x | [On track]{ badge = jade } |

## Rollout Checklist {#rollout}

- Enable shadow dual-write across US-East and EU-West partitions for 48 hours.
- Verify cryptographic digest parity between legacy polling batches and append-log commits.
- Promote primary traffic in 25% increments while monitoring dead-letter replay depth.
