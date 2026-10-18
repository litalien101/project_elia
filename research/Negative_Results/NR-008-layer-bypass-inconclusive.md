# NR-008 — Per-Layer Bypass Is Inconclusive Under Nondeterminism

**Claim tested:** bypassing one cache-bank layer identifies the layer that
introduces C1 divergence.

**Control:** exact Qwen3 CPU-paged invocation with a 5500 MiB cache, batch 1,
seed 42, temperature 0, plus callback-local scratch vectors. The baseline and
layer-47 bypass were each run twice.

**Observed:** baseline outputs were `Paris` and `a`; layer-47 bypass outputs
were also `Paris` and `a`. Cache statistics were present and evictions were
zero.

**Disposition:** inconclusive. Because the bypassed and baseline paths both
remain nondeterministic, no layer can be blamed or cleared. The next experiment
must isolate one graph operation and compare source and cache-bank execution
without full-generation scheduler variability.
