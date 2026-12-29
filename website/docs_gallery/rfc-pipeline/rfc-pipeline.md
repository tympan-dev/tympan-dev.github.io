+++
title = "Order Pipeline v2 Architecture RFC"
subtitle = "Cut p99 settlement latency from 3.9 s to 280 ms with zero lost reviewer comments"
kit = "executive"
page = "pageless"
kind = "rfc"

[meta]
author = "Tympan Press Engineering"
status = "Accepted"
date = "2026-12-29"
+++

# Executive Summary {#summary}

This RFC replaces the legacy polling settlement worker with an event-driven pipeline linking
[edge-gateway]{ service = blue }, [ledger-queue]{ service = iris }, and
[append-ledger]{ service = jade }. See @sec:architecture and @fig:pipeline for the 40~ms edge
ingest budget.

::: callout { role = decision, title = "Architecture Decision" }
Rollout is reversible per tenant with zero schema-breaking changes and [Accepted]{ badge = jade }
sign-off from storage, payments, and reliability owners.
:::

# System Architecture {#architecture}

The diagram below is compiled directly in-process by Tympan `v0.10.0` and embedded as exact vector
Bézier paths in PDF (and 3x rasterized PNG in HTML and `.pptx`):

::: figure pipeline { src = "figures/pipeline.toml", caption = "End-to-end event-driven order pipeline compiled in-process by Tympan 0.10.0" }

Transient write faults route into [dead-letter-replay]{ service = orange }, while every committed
batch emits a verifiable SHA-256 checkpoint into [digest-log]{ service = slate }. If a diagram
fails a geometry check, Frisket surfaces the exact Tympan diagnostic under `F003`.

## Latency & Throughput Targets {#targets}

| Service | Stage | Baseline p99 | Target p99 | Speedup | Status |
| --- | --- | ---: | ---: | ---: | --- |
| [edge-gateway]{ service = blue } | Edge Ingest | 180~ms | 40~ms | 4.5x | [Verified]{ badge = jade } |
| [ledger-queue]{ service = iris } | Queue Dispatch | 620~ms | 55~ms | 11.3x | [Verified]{ badge = jade } |
| [append-ledger]{ service = jade } | Ledger Commit | 3100~ms | 185~ms | 16.8x | [Canary]{ badge = blue } |
| [digest-log]{ service = slate } | End-to-End Total | 3900~ms | 280~ms | 13.9x | [On track]{ badge = jade } |

## Rollout Checklist {#rollout}

- Enable shadow dual-write between [edge-gateway]{ service = blue } and [append-ledger]{ service = jade } across US-East and EU-West partitions for 48 hours.
- Verify cryptographic digest parity in [digest-log]{ service = slate } before draining legacy polling batches.
- Promote primary traffic in 25% increments while monitoring [dead-letter-replay]{ service = orange } queue depth.
