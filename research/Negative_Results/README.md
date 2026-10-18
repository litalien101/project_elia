# Negative Results Register

Negative results are first-class evidence. A rejected explanation remains in the
record so future work does not repeat it without new evidence.

- [NR-001 — Slot-map transfer corruption not reproduced](NR-001-map-transfer.md)
- [NR-002 — Asynchronous map copy is not sufficient explanation](NR-002-async-copy.md)
- [NR-003 — MADV behavior is not the root cause](NR-003-madvise.md)
- [NR-004 — Format-unsafe zero-block heuristic rejected](NR-004-zero-block.md)
- [NR-005 — Mutex is not a correctness fix](NR-005-mutex.md)
- [NR-006 — Unconditional split synchronization is not sufficient](NR-006-unconditional-split-sync.md)
- [NR-007 — Stable global slots do not restore equivalence](NR-007-direct-slot-map.md)
- [NR-008 — Per-layer bypass is inconclusive](NR-008-layer-bypass-inconclusive.md)
- [NR-009 — Permuted Q2_K cache bank is equivalent in a single operation](NR-009-cache-bank-permutation.md)
- [NR-010 — Forced-copy allocator lifetime patch is not a safe fix](NR-010-forced-copy-lifetime.md)
- [NR-011 — GET_ROWS output protection is not yet an operational fix](NR-011-get-rows-output-lifetime.md)
- [NR-012 — Retaining forced slot-map copies is not a safe alias fix](NR-012-targeted-slot-map-retention.md)
- [NR-013 — Input/output flags on forced map copies do not restore C1](NR-013-forced-copy-input-output.md)
- [NR-014 — Downstream route-ID copy does not repair GET_ROWS aliasing](NR-014-downstream-route-id-copy.md)
