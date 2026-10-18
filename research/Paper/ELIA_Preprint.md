# ELIA: Expert-Layered Inference Architecture

## Draft status

Working preprint outline. No final performance or quality claim is made. Results
remain preliminary until M1 passes and D2/D3 are frozen.

## Abstract

ELIA studies hierarchical expert materialization for memory-constrained MoE
inference. Instead of treating an expert as simply resident or absent, ELIA
selects among router metadata, an expert sketch, a compressed expert, and a full
expert fallback. The evaluation compares full residency with bounded paging and
then with staged representations using memory, expert traffic, latency, and
output quality. The current implementation demonstrates real bounded expert
residency and synthetic locality benefits, but its paged execution path still
has an unresolved correctness mismatch against full residency. This draft
therefore reports a research method and diagnostic evidence, not a completed
quality-preserving result.

## 1. Introduction

Large MoE models reduce active computation but retain substantial routed weight
storage. Commodity systems often cannot keep the routed weights resident. ELIA
asks whether the representation of an expert can be chosen progressively, using a
full expert only when a lower tier is insufficient.

## 2. Research question and hypothesis

State H1, H2, and H3 from the research directory. Define full residency as C0,
bounded full-expert paging as C1, and staged materialization as C2/C3.

## 3. Related work

To be completed from primary literature on MoE routing, memory systems, model
compression, speculative execution, caching, and approximate computation. No
related-work claim is complete until its citation is added and checked.

## 4. Methodology

Describe the tier hierarchy, residency manager, confidence gate, promotion,
prefetch, eviction, and measurement provenance. Include the invariants in
TDD-001 and TDD-002.

## 5. Experimental setup

Use the artifact manifest, frozen D2/D3 suites, C0/C1 controls, and repeated
cold/warm runs. Report hardware, kernel, compiler, model identity, command line,
and raw-log locations.

## 6. Results

Current evidence: C1 is operational but not equivalent to C0; map transfer
mismatch was not reproduced; synthetic cache locality improves reuse. Tiered
quality results are not yet available.

## 7. Discussion and limitations

Memory savings without semantic equivalence are insufficient. Disk latency,
quantized representation fidelity, scheduler reentrancy, and held-out task
coverage remain material limitations.

## 8. Future work

Pass M1, implement Tier 1 with a format-safe sketch, evaluate promotion and
prediction, then complete the benchmark and artifact package.

## 9. Reproducibility

Attach [Artifact Manifest](../Artifact_Manifest.md), experiment records, raw
logs, and exact source/model/dataset identities.
