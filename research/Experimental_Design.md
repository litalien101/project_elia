# ELIA Experimental Design v1

**Status:** protocol specification; measurements are recorded separately.

## Experimental unit

An experimental unit is one model/runtime configuration evaluated over a frozen
prompt or task case, seed, residency policy, representation tier, and storage
condition. A report must include enough metadata to repeat the unit.

## Controls

| ID | Control | Purpose |
|---|---|---|
| C0 | Full residency, no MoE cache | Quality and execution control |
| C1 | Bounded cache of full experts | Isolate residency and scheduling |
| C2 | Tiered sketch/compressed/full path | Measure representation approximation |
| C3 | Predictive tier selection | Measure prediction benefit and cost |

## Independent variables

- Expert residency budget and per-layer slot capacity.
- Representation tier and compression level.
- Sketch fidelity and confidence threshold.
- Prefetch depth and admission policy.
- Eviction policy and locality batching.
- Storage condition: warm page cache, cold start, and repeated run.
- Context length, batch size, thread count, and seed.

## Dependent variables

- Peak RSS and resident model/cache bytes.
- Expert bytes uploaded, read, or promoted.
- Page faults or storage activity where available.
- Prompt latency, per-token latency, throughput, and p95 latency.
- Top-1 token agreement and exact output agreement against C0.
- Logit cosine/KL divergence when logits are captured.
- Task accuracy and abstention/promotion rate.
- Failure count: corruption, crash, timeout, or memory-budget violation.

## Datasets and cases

- **D0 diagnostic controls:** fixed prompts such as `The capital of France is`,
  plus route-diverse probes. These diagnose execution and are not a quality
  benchmark.
- **D1 routing traces:** synthetic and recorded expert-route sequences used to
  evaluate cache locality, eviction, and predictor behavior.
- **D2 held-out language cases:** a frozen prompt set not used to tune sketches or
  thresholds. Dataset identity and license must be recorded before use.
- **D3 task suite:** bounded factual, extraction, transformation, and reasoning
  cases with explicit scoring. No private conversations enter the suite.

D2 and D3 are planned; their hashes must be added to the artifact manifest before
claims are made from them.

## Protocol

1. Record the artifact manifest before running the comparison.
2. Run C0 first, with at least three repetitions after one declared warm-up
   policy. Preserve raw stdout/stderr and machine-readable metrics.
3. Run the comparison arm with identical model, context, seed, threads, and
   prompt ordering.
4. Separate cold and warm storage conditions. Do not mix them in one aggregate.
5. Capture every fallback, promotion, eviction, and failure event.
6. Compare outputs before aggregating latency or memory.
7. Report median, p95, and the complete run count. Retain raw logs.
8. Register negative results when a proposed explanation is ruled out.

## Correctness gates

- **G0:** source and destination slot maps match after transfer.
- **G1:** cache-bank bytes match the selected source expert slices.
- **G2:** controlled `MUL_MAT_ID` output matches the full expert view.
- **G3:** end-to-end C1 output is deterministic and matches C0.
- **G4:** only after G3 may C2/C3 quality results be interpreted.

## Decision rules

A configuration fails if it violates the memory budget, crashes, times out,
produces silent corruption, or misses the predeclared quality/latency bound. A
configuration with a lower score is not discarded; it is recorded as a negative
result with the failed gate and raw artifact references.

## Experiment registry

- [ELIA-EXP-001: Full residency versus paged full experts](Experiments/EXP-001-full-vs-paged/README.md)
- [ELIA-EXP-002: Slot-map transfer validation](Experiments/EXP-002-map-transfer/README.md)
- [ELIA-EXP-003: Callback state and determinism](Experiments/EXP-003-callback-state/README.md)
- [ELIA-EXP-004: Tiered materialization](Experiments/EXP-004-tiered-materialization/README.md)
- [ELIA-EXP-005: Runtime route-ID handoff](Experiments/EXP-005-runtime-route-id-handoff/README.md)
