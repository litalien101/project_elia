# ELIA Research Proposal v1

**Title:** Hierarchical Expert Materialization for Memory-Constrained MoE
Inference  
**Project:** ELIA — Expert-Layered Inference Architecture  
**Status:** Research proposal; baseline diagnosis in progress  
**Date:** 2026-10-17

## Abstract

ELIA investigates whether a very large mixture-of-experts model can run on
commodity hardware by materializing only the minimum representation of each
expert required for the current inference step. The proposed hierarchy ranges
from router metadata and compact expert sketches to compressed experts and full
expert weights. The central claim is conditional: a lower-memory representation
is useful only if it preserves a predeclared quality bound and does not make
latency unusable. Full-residency inference is the control. Paging, prediction,
locality scheduling, eviction, compression, and KV reduction are mechanisms
under evaluation, not the contribution by themselves.

The project currently has a real GGUF pager and measured cache behavior, but the
paged execution path has not yet reached deterministic full-residency
 equivalence. The present work is therefore a research baseline and
correctness investigation, not a completed performance claim.

## Problem and importance

MoE models expose a favorable active-parameter profile: only a subset of experts
is selected per token, but their routed weights can still exceed available RAM.
Conventional paging treats an expert as present or absent. ELIA asks a stronger
question: **how much of an expert must exist right now?** If a compact sketch can
answer most requests and only uncertain cases require promotion, memory traffic
may fall without requiring the whole routed model to remain resident.

A useful result would make large-model inference more accessible on small
machines. A negative result would still identify the latency, fidelity, or
scheduling boundary at which staged representations stop being useful.

## Central hypothesis

> A hierarchical expert representation system can reduce active memory and
> expert-weight traffic while preserving a predeclared output-quality bound,
> because most routed expert computations can be served by a lower-fidelity
> representation and promoted selectively when confidence is insufficient.

The operational form is [H1](Hypotheses/H1-hierarchical-materialization.md).
The correctness prerequisite is [H2](Hypotheses/H2-deterministic-residency.md).
The latency and traffic question is [H3](Hypotheses/H3-predictive-materialization.md).

## Proposed architecture

```text
Resident layer
  Router metadata
  Shared backbone
  Expert sketches
  Confidence / prediction engine

Cold layer
  Compressed experts
  Full expert tensors
  Storage and admission metadata

Inference path
  route -> choose minimum tier -> execute -> score confidence
        -> promote on uncertainty -> record representation and cost
```

The first implementation will retain a full-expert fallback. No sketch is
allowed to silently replace a full expert when the confidence gate is unknown.

## Baseline and comparison arms

- **C0: Full residency.** All routed expert tensors remain available to the
  inference backend. This is the correctness and quality control.
- **C1: Paged full experts.** Full expert tensors are loaded into bounded cache
  slots and evicted. This isolates residency management from representation
  approximation.
- **C2: Tiered experts.** A sketch or compressed representation serves a route
  first, with promotion to a full expert when confidence is low.
- **C3: Predictive tiering.** The predictor uses route history, layer position,
  token context, and cache state to pre-materialize the likely required tier.

C1 must pass deterministic correctness checks before C2 or C3 can support a
quality claim.

## Method

1. Freeze the model, source, compiler, hardware, prompt set, seed, and runtime
   flags in an artifact manifest.
2. Run C0 and capture output tokens, logits when available, latency, peak RSS,
   resident bytes, and expert traffic.
3. Run C1 at several residency budgets with cold and warm storage conditions.
4. Diagnose any divergence against C0 before adding approximation.
5. Implement one tier at a time, with a full-expert fallback and confidence
   logging.
6. Evaluate held-out prompts and task categories that were not used to tune the
   representation or predictor.
7. Publish both positive and negative results with exact artifact references.

## Measurements

Primary measurements are peak host RSS, model and cache resident bytes, expert
bytes transferred, page faults or equivalent storage activity, prompt and token
latency, throughput, top-1 token agreement, logit divergence, task accuracy,
and promotion rate. Report median and p95 where repeated runs permit it.

## Provisional success criteria

These targets are **provisional preregistration values**, not achieved results;
they must be locked before the first Tier-1 quality experiment:

- active-memory reduction of at least 80% versus C0 at the same model and context;
- at least 99% top-1 token agreement on the declared deterministic suite;
- task accuracy within 1 percentage point of C0 on the held-out task suite;
- p95 latency no more than 2x C0 for a memory-saving configuration;
- no silent fallback, data corruption, or unbounded resident-memory growth.

The first gate is stricter: C1 must be deterministic and equivalent to C0 on the
control prompts before C2/C3 are interpreted as quality-preserving.

## Scope boundaries

Included: CPU-first inference, bounded host memory, MoE expert residency,
expert representations, prediction, storage traffic, and reproducible
measurement.

Excluded from the current claim: consciousness, general intelligence, training a
new foundation model, cloud-provider substitution, private user data, and a
claim that compression alone creates broad reasoning.

## Risks and mitigations

- **Disk latency dominates:** measure cold/warm storage separately and include
  traffic and p95 latency in the gate.
- **Deterministic but wrong execution:** compare every tier with C0 and retain a
  full fallback.
- **Sketch fidelity is insufficient:** promote on confidence failure and report
  the failure rate rather than hiding it.
- **Overfitting to diagnostic prompts:** keep a held-out suite and freeze it
  before tuning.
- **Reproducibility drift:** require the artifact manifest for every report.

## Expected contribution

The intended contribution is a measurable **minimum-sufficient expert
representation** policy: a runtime that chooses how much of an expert must be
materialized, records why, and proves the quality and cost of that choice. The
pager and cache are enabling infrastructure for that claim.

## Representation terminology and evaluation split

The proposal uses **route- and input-conditioned compact surrogate** instead of
“sufficient statistic” unless a formal sufficiency property is proved. The
surrogate is evaluated against the full expert with a declared normalized output
error. Representation novelty, fidelity-tier decision policy, and end-to-end
systems benefit are separate claims. ELIA may use an established compression
method and still contribute a decision policy, but neither claim is accepted
without ablations against fixed compressed execution, conventional paging, and
full-expert execution.
