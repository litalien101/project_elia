# TDD-002 — Tiered Expert Materialization

**Status:** design; blocked until H2/G3 passes.

## Tiers

| Tier | Representation | Role |
|---|---|---|
| 0 | Router identity, centroid, metadata | route and confidence prior |
| 1 | Expert sketch | cheap approximate response |
| 2 | Compressed expert | higher-fidelity response |
| 3 | Full expert | correctness fallback |

## Promotion policy

The runtime executes the lowest tier whose declared error estimate is within the
current budget. Low confidence, an out-of-distribution route, or a failed
validation promotes the request. Every promotion records the reason and cost.

## Safety

No tier may be called quality-preserving until compared with C0 on held-out data.
Quantized block alignment and tensor shape are part of the representation
contract; arbitrary byte truncation or zeroing is prohibited.

## Calibration and cost requirements

A confidence score is an estimate of sketch error, not evidence of correctness.
Offline calibration compares each sketch response with the full-expert response
on a calibration set, then evaluates acceptance coverage and accepted error rate
on a disjoint held-out set. The online path must promote when the configured risk
rule is not satisfied; it cannot compute the actual error as a hidden check.

The admission policy must compare the full cost of sketch execution with direct
higher-tier execution. Promotion includes storage reads, queueing, waiting,
higher-tier computation, and repeated work. CPU experiments report real elapsed
time, p95 latency, and bytes moved in addition to nominal model size.
