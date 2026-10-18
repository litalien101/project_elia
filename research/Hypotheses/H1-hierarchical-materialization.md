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

## Representation and confidence contract

ELIA uses **route- and input-conditioned compact surrogate** rather than
“sufficient statistic.” For hidden state `h`, expert `e`, and sketch `S_e`,
let `ŷ = S_e(h)` and `y = E_e(h)` be the sketch and full-expert outputs. The
primary offline error is:

`epsilon(h,e) = ||ŷ - y||_2 / (||y||_2 + delta)`, with `delta > 0`.

The runtime cannot observe `epsilon` without also running the full expert. It
therefore uses an error predictor calibrated offline on full-expert comparisons.
The evaluation reports predicted error, actual sketch error, acceptance coverage,
and the accepted error rate separately on held-out routes and inputs. Any
confidence or coverage claim must include sample counts and uncertainty
intervals; calibration on one workload is not treated as a distribution-free
guarantee.

The sketch arm is accepted only when its measured expected cost is below direct
higher-fidelity execution:

`C_sketch = C_compute + C_confidence + P(promotion) * C_promotion + C_unhidden_stalls`.

Promotion cost includes storage access, waiting, higher-tier compute, and any
repeated work. The representation, decision policy, and systems integration are
separate ablations and may succeed or fail independently.
