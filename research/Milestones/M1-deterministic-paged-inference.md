# M1 — Deterministic Paged Inference

**Status:** not achieved.

Acceptance requires C1 to match C0 on the control suite, be deterministic across
repeated runs, maintain the memory cap, and provide complete raw logs. Current
paged output can diverge and is not deterministic, so M1 remains open.

Next gate: correct the confirmed route-ID handoff mismatch, then rerun the cache-bank/MUL_MAT_ID and full-residency equivalence controls.
