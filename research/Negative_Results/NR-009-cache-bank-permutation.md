# NR-009 — Permuted Q2_K Cache Bank Is Equivalent in a Single Operation

**Claim tested:** a cache bank that stores each expert at a remapped slot,
paired with the corresponding remapped expert IDs, changes the result of the
CPU `MUL_MAT_ID` operation.

**Control:** isolated artifact-only CPU probe using Q2_K weights with dimensions
`[K=256, R=16, experts=8]`, four routed experts per batch row, nine batch rows,
and a fixed nontrivial expert-to-slot permutation. The source layout and
permuted cache-bank layout used the same quantized bytes; only the storage slot
and ID mapping changed. The probe compared the complete F32 output vectors.

**Observed:** `max_abs=0`, `rms=0`, `exact_mismatches=0`, exit status 0. The
isolated CPU `test-backend-ops` harness also passed all three Q2_K
`MUL_MAT_ID` reference-versus-tiled cases.

**Disposition:** the generic CPU `MUL_MAT_ID` operation and a correctly remapped
Q2_K bank are not sufficient explanations for the full-generation divergence.
This does not prove the production callback's bank bytes or IDs are correct at
every layer and scheduler boundary; it narrows the remaining investigation to
runtime graph construction, views/strides, state reuse, or the handoff between
the callback and the model graph. The probe artifacts remain isolated and
production source and service were unchanged.
