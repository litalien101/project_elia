# TDD-003 — Predictive Prefetch

**Status:** design; no end-to-end result yet.

## Inputs

Recent route IDs, layer position, token position, task-family locality, current
resident set, confidence history, storage queue depth, and observed promotion
latency.

## Policy

Predict a distribution over likely next experts and tiers. Prefetch only when
expected saved stall time exceeds transfer cost and memory pressure remains
below the declared cap. Requests with dependencies cannot be reordered by the
locality scheduler.

## Evaluation

Report precision, recall, lead time, wasted bytes, late misses, p50/p95 latency,
and quality against a reactive policy at the same memory budget.
