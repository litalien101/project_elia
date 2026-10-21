# Related Work: Hierarchical MoE Materialization

**Review date:** 2026-10-20
**Status:** preliminary primary-source review; not exhaustive and not a novelty or patent opinion.

## Question

ELIA's proposal asks whether a runtime can serve a routed MoE expert from progressively richer representations (compact surrogate/sketch, compressed expert, full expert), promoting to a more expensive representation when confidence is inadequate, under a constrained host-memory budget. The existing proposal separately includes paging, route prediction, and locality scheduling. This note checks whether those pieces are already present in closely related MoE inference systems.

## Closest overlaps

| Work | What the paper reports | Overlap with ELIA | Difference that still needs verification |
|---|---|---|---|
| [SPICE (2026)](https://arxiv.org/abs/2608.21240) | Predicts upcoming expert routes; uses shared-expert plus low-rank residual surrogates for selected low-confidence cache misses; executes other misses exactly on CPU or by fetching weights to GPU. It reports GPU-based MoE experiments. | **Very close.** It combines prediction, confidence-gated approximate expert substitution, and exact recovery. This overlaps the central “surrogate first, promote/recover when needed” mechanism. | SPICE is a GPU-offload scheduler using a shared expert and a trained low-rank residual surrogate. ELIA's proposal describes a tiered representation policy and a CPU/host-memory target. Different hardware or representation labels alone do not establish a contribution. A direct algorithmic and measured comparison is required. |
| [MoE-CORE (2026)](https://arxiv.org/abs/2610.01950) | Coordinates offloading and residency with nonuniform layer cache capacity, routing-history-aware replacement, and cross-layer prefetching. Its primary path executes router-selected experts exactly; it also reports an optional score-based substitution path. | **Strong systems overlap** with ELIA's expert residency, cache, prediction, and scheduling questions. | MoE-CORE targets an NPU memory cap and has a different runtime and hardware setup. Whether its optional substitution implements a representation hierarchy comparable to ELIA requires source-level comparison. |
| [Mira (2026)](https://arxiv.org/abs/2609.38090) | Couples predictive expert staging, adaptive GPU caching, and a tailored quantization format for memory-constrained MoE inference. | **Overlap** with ELIA's predictive materialization, cache policy, and compressed expert tiers. | Its reported target is single-GPU inference. The algorithm, fidelity gate, and hardware results need comparison with ELIA's exact design. |
| [Edge0 (2026)](https://arxiv.org/abs/2609.18063) | Streams a 35B MoE from SSD, uses a learned per-layer pre-router to predict/replace routing, and trains a recovery LoRA. It reports operation on a 24-GB machine with 3-GB peak active memory. | **Overlap** with low-memory streaming, route prediction, and recovering quality after approximation. | Edge0 modifies the routing path and trains recovery adapters; ELIA's proposal intends to preserve the target router and choose expert representation tiers. That is a potentially meaningful distinction, but it must be tested against Edge0 and equivalent baselines. |
| [MoE-Infinity (2024; revised 2025)](https://arxiv.org/abs/2401.14361) | Uses observed expert-activation traces to guide expert cache replacement and prefetching on personal machines. | **Established prior art** for expert-level cache policy and trace-informed prefetch. | Its main mechanism is caching full experts; it does not by itself establish the tiered approximate-representation mechanism. |
| [Speculating Experts (2026)](https://arxiv.org/abs/2603.19289) | Uses internal model representations to predict future experts so transfers can overlap with computation. | **Established prior art** for learned expert prefetch and route prediction. | Its stated focus is speculative expert execution/prefetch rather than a hierarchy of expert representations. |

The table records claims made by the papers' abstracts and, for SPICE, its full paper. It does not independently reproduce their results or compare implementations. Preprints may change; exact versions and artifacts should be frozen before a formal review.

## Assessment

**Confirmed from the existing ELIA research record:** the proposed experiment separates full-resident execution, paged full experts, tiered experts, and predictive tier selection. Its acceptance protocol requires the paged full-expert arm to match the fully resident control deterministically before tiered quality results are interpreted.

**Confirmed by this preliminary literature review:** paging/caching, route prediction/prefetch, expert quantization, and confidence-aware low-rank surrogate substitution each have direct prior art. SPICE is the closest conceptual overlap with ELIA's surrogate-plus-promotion proposal. The broad claim “hierarchically materialize experts and promote on uncertainty” is not defensible as novel on the evidence reviewed here.

**Still open:** whether ELIA's exact representation contract, promotion rule, and CPU-first memory hierarchy produce an advantage that these papers do not. Hardware differences alone are insufficient. The existing route-ID handoff bug also prevents valid quality or performance claims: the current research README records that the CPU `MUL_MAT_ID` consumer can read stale or duplicated slot IDs. Resolve and pass the existing C0/C1 correctness gate before implementing or evaluating approximate tiers.

**Unknown:** whether other papers, implementations, patents, or work published after this search contain a closer match. This is not an exhaustive literature, implementation, or patent search.

## Defensible research question to test

> Under a fixed model and a declared memory limit, can an exact-router CPU-first runtime select among full, compressed, and compact per-expert representations using a calibrated output-error bound, and achieve a better quality–memory–latency frontier than full-expert paging, fixed quantization, and confidence-gated low-rank surrogate recovery?

This is a question, not a novelty claim. Before proposing a contribution, specify the representation construction, the online fidelity estimator and its calibration, the promotion/rollback rule, and the cost model. Compare against at least SPICE's surrogate-plus-exact-recovery idea and conventional cache/prefetch methods where the hardware permits. Report quality, peak RSS, resident bytes, bytes read, latency distributions, promotion frequency, and failures under the same model, prompts, memory budget, and host. If ELIA cannot beat these controls or preserve correctness, record the negative result and revise the hypothesis.

## Immediate research order

1. Fix the confirmed route-ID lifetime/backend-placement issue and pass C0/C1 deterministic equivalence. No tiered result is interpretable before this.
2. Reproduce or audit SPICE's surrogate and exact-recovery design, MoE-CORE's residency scheduler, and Edge0's routing replacement from their primary papers and available code. Record differences at the algorithm and systems level.
3. Only then decide whether the existing tiered-representation experiment has a specific, measurable gap. Update the claim and preregister a direct baseline before running it.

## Sources

- Lyu, Li, and Jia. [SPICE: Speculative Prefetching with Low-Rank Expert Surrogates and Heterogeneous Orchestration for MoE Inference Acceleration](https://arxiv.org/abs/2608.21240), arXiv v2, 2026.
- Yang et al. [MoE-CORE: Coordinated Expert Offloading and Residency for Memory-Constrained MoE Inference](https://arxiv.org/abs/2610.01950), arXiv v1, 2026.
- Yadav and Asgari. [Mira: Memory-Efficient MoE Inference Using Adaptive Caching and Predictive Expert Staging](https://arxiv.org/abs/2609.38090), arXiv v1, 2026.
- Lin et al. [The Other Half of the Memory Wall: Serving 35B MoEs from SSD with Trained Routing Prediction](https://arxiv.org/abs/2609.18063), arXiv v2, 2026.
- Xue et al. [MoE-Infinity: Efficient MoE Inference on Personal Machines with Sparsity-Aware Expert Cache](https://arxiv.org/abs/2401.14361), arXiv v3, 2025.
- Madan et al. [Speculating Experts Accelerates Inference for Mixture-of-Experts](https://arxiv.org/abs/2603.19289), arXiv v1, 2026.
