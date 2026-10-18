# ELIA-EXP-004 — Tiered Expert Materialization

**Status:** planned; blocked on H2/G3.

## Question

Can a sketch or compressed expert serve most routed requests, with confidence
gating and promotion to a full expert only when needed?

## Planned arms

- C0 full residency.
- Tier 0 router metadata only.
- Tier 1 expert sketch.
- Tier 2 compressed expert.
- Tier 3 full expert fallback.

## Entry criteria

H2/G3 must pass for C1. The sketch format, confidence threshold, held-out D2/D3
cases, and provisional quality targets must be frozen before collection.

## Planned outputs

Promotion precision/recall, sketch hit rate, full-promotion rate, bytes moved,
peak memory, p50/p95 latency, token agreement, task accuracy, and failure logs.
