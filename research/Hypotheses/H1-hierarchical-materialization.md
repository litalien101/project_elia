# H1 — Hierarchical Expert Materialization

**Status:** proposed; not yet tested with expert sketches.

## Claim

For a fixed MoE model, prompt suite, and hardware budget, selecting the minimum
sufficient representation from a hierarchy of router metadata, expert sketch,
compressed expert, and full expert will reduce active memory and expert traffic
while preserving a predeclared output-quality bound against full residency.

## Operational definition

Let `M0` be peak active memory for C0 full residency and `Mt` the peak for a
tiered configuration. Let `Q0` and `Qt` be the declared quality measures, and
`B0` and `Bt` the expert bytes transferred. H1 is supported only if all
predeclared thresholds hold on the held-out suite:

- `(M0 - Mt) / M0 >= 0.80` (provisional target);
- top-1 token agreement `>= 0.99` (provisional target);
- task accuracy loss `<= 1` percentage point (provisional target);
- `Bt < B0` and p95 latency remains within the declared bound.

These values are research targets, not observed results.

## Falsification

H1 is falsified for a configuration if memory reduction does not meet the locked
target, quality falls below the bound, the predictor promotes nearly every route,
or storage latency makes the latency bound fail. A failed configuration does not
falsify every possible hierarchy; report the failed tier and conditions.

## Required evidence

`ELIA-EXP-004`, a frozen D2/D3 suite, a C0 control, an artifact manifest, raw
promotion/traffic logs, and a benchmark report with confidence intervals or
complete run distributions.
