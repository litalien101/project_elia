# ELIA Research Program

**ELIA — Expert-Layered Inference Architecture**

This directory is the authoritative research record for ELIA's investigation of
hierarchical expert materialization for memory-constrained mixture-of-experts
(MoE) inference. It separates hypotheses, methods, observations, rejected
explanations, implementation designs, and publication claims.

## Research status

**Stage:** baseline and correctness diagnosis. **Claim status:** no hierarchical
materialization result has been demonstrated yet. The current paged path can run
inside the target memory envelope, but it does not yet reproduce full-residency
outputs deterministically. An isolated production trace now confirms a route-ID
handoff mismatch between the cache callback and the consuming MUL_MAT_ID graph
operation. That correctness gate precedes any quality claim for expert sketches.

## Evidence labels

- **Observed:** directly recorded from a command, artifact, or source inspection.
- **Reproduced:** observed in at least two independently recorded runs under the
  same declared protocol.
- **Planned:** proposed protocol or target that has not been measured.
- **Provisional:** a target declared before the associated experiment; it is not
  a result.
- **Rejected:** a hypothesis tested and ruled out by the recorded evidence.
- **Open:** unresolved and still eligible for investigation.

No document may turn a planned target into an observed result by implication.

## Index

- [Research Proposal](Research_Proposal.md)
- [Related Work](Related_Work.md) — preliminary comparison; novelty remains unestablished.
- [Experimental Design](Experimental_Design.md)
- [Hypotheses](Hypotheses/README.md)
- [Experiments](Experiments/README.md)
- [Lab Notebook](Lab_Notebook/README.md)
- [Negative Results](Negative_Results/README.md)
- [Technical Designs](Technical_Designs/README.md)
- [Benchmark Reports](Benchmarks/README.md)
- [Milestones](Milestones/README.md)
- [Paper Draft](Paper/ELIA_Preprint.md)
- [Artifact Manifest](Artifact_Manifest.md)
- [Reproducibility Run Index](Run_Index.md)
- [Qwen1.5 Pager Artifact Manifest](Artifact_Manifest-Qwen1.5-Pager.md)

## Research questions

1. Can a large MoE model execute within a 16 GB host-memory budget while
   preserving a declared output-quality bound?
2. Can the minimum sufficient expert representation be selected hierarchically
   rather than materializing every selected expert in full?
3. Can prediction and staged materialization reduce memory traffic enough that
   disk latency does not erase the memory benefit?
4. Which correctness and scheduling constraints are required before a tiered
   representation is safe?

## Document identifiers

- Hypotheses: `H<n>`
- Experiments: `ELIA-EXP-<nnn>`
- Negative results: `NR-<nnn>`
- Technical designs: `TDD-<nnn>`
- Benchmark reports: `BR-<nnn>`
- Milestones: `M<n>`

Every experimental claim must point to an experiment record and an artifact
manifest. Every rejected explanation must point to the data that rejected it.


## Latest confirmed blocker

The cache callback can produce a correct source-to-slot mapping and matching
source/cache-bank bytes, but the consuming CPU MUL_MAT_ID operation can read
stale or duplicated slot IDs within the same generation. See [ELIA-EXP-005 —
Runtime route-ID handoff](Experiments/EXP-005-runtime-route-id-handoff/README.md).
The next implementation gate is to trace and correct the slot tensor's lifetime
and backend placement, then rerun the C0/C1 equivalence controls.
