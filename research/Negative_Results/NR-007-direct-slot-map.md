# NR-007 — Stable Global Slots Do Not Restore Equivalence

**Claim tested:** replacing runtime LRU slot permutation with stable
layer/expert slot identities restores full-residency output.

**Control:** isolated Qwen3 CPU-paged C1 invocation, 5500 MiB cache, batch 1,
seed 42, temperature 0. The diagnostic assigned slot = layer index × expert
count + expert index when total capacity could hold all layer/expert pairs.

**Observed:** three exact runs emitted `Paris`, `Paris`, and `Paris`, with zero
evictions. The full-residency control emits `a`.

**Disposition:** rejected as a complete fix. Stable slot identity removes this
source of run-to-run variation, but the remaining semantic mismatch is in the
cache-bank/view or `MUL_MAT_ID` execution path. The isolated source and binary
were restored after the diagnostic.
