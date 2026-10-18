# NR-006 — Unconditional Split Synchronization Is Not Sufficient

**Claim tested:** waiting for the previous scheduler split before every split
restores deterministic C1 output.

**Control:** isolated CPU-paged C1 invocation, Qwen3-30B-A3B-Q2_K, 5500 MiB
MoE cache, batch 1, seed 42, temperature 0. The diagnostic changed only the
isolated ggml backend scheduler condition and was reverted after the run.

**Observed:** the cache allocated 3375 slots at 54.9% of the 48-layer expert
population and reported zero evictions. Three exact repeated runs emitted `a`,
`Paris`, and `a`; cache statistics were present in every run.

**Disposition:** rejected as a sufficient fix. Eviction pressure and scheduler
split overlap remain insufficient explanations. The next experiment must
compare a source expert tensor and its populated cache-bank view through the
same `MUL_MAT_ID` operation.
