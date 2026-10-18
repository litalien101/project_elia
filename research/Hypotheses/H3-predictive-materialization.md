# H3 — Predictive Materialization Reduces Traffic

**Status:** planned; no predictive sketch result yet.

## Claim

A predictor using recent route history, layer position, task family, and current
residency state can materialize the right expert tier early enough to reduce
expert bytes transferred and p95 latency relative to reactive loading at the
same quality bound.

## Measures

- prediction precision, recall, and lead time;
- bytes transferred per generated token;
- promotions, late misses, and wasted prefetches;
- p50/p95 latency and throughput;
- output agreement against C0.

## Falsification

H3 fails if predictive loading does not reduce traffic, increases p95 latency
beyond the locked bound, or causes quality loss through incorrect or late
materialization. A predictor that saves traffic but increases latency is reported
as a negative result for the latency objective.
