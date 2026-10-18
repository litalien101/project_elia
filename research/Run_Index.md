# ELIA Reproducibility Run Index

This index maps research records to owner-retained raw artifacts. Raw logs and
model weights remain under the isolated artifact root and are not copied into
the project repository.

| Record | Raw artifact | Output / metrics | Timed RSS | Status |
|---|---|---|---|---|
| C0 full residency | measurements-cpu-paged/cpu-fullres-baseline-20261017.log and .out | Output a; prompt eval 975.99 ms | 11,101,840 KiB | Observed control |
| C1 4096 exact timed | measurements-cpu-paged/cpu-cache-4096-clean-20261017.log and .out | Output Paris; 658 hits; 1,262 misses; 34.27% hit rate; 0 evictions | 5,139,928 KiB | Observed, correctness mismatch remains |
| C1 4096 repeats | measurements-cpu-paged/clean-valid-repeat-4096-*.log and .out | Output variation (Paris / a); cache statistics present | Not captured per repeat | Observed nondeterminism |
| C1 384 | measurements-cpu-paged/cpu-cache-384-clean-final-20261017.log and .out | 420 hits; 1,500 misses; 1,117 evictions | 1,606,612 KiB | Observed bounded residency |
| C1 384 no madvise | measurements-cpu-paged/cpu-cache-384-no-madvise-interior-20261017.log and .out | Diagnostic arm | Captured in raw log | Diagnostic |
| Map-copy trace | measurements-cpu-paged/map-copy-trace-valid-1792276328.log | Six layer-0 map snapshots matched | N/A | Negative-result evidence |
| Mutex callback arm | measurements-cpu-paged/mutex-valid-4096-*.log | Deterministic Paris in diagnostic repeats | Not consistently captured | Diagnostic |
| Local scratch arm | measurements-cpu-paged/local-scratch-valid-4096-*.log | Deterministic Paris in diagnostic repeats | Not consistently captured | Diagnostic |
| NR-007 direct slots | measurements-cpu-paged/direct-slot-5500-1..3-20261017.log and .out | 5500 MiB, stable global slots, 0 evictions; outputs Paris / Paris / Paris | Not captured per repeat | Negative result; source and binary restored |
| NR-006 scheduler sync | measurements-cpu-paged/unconditional-sync-5500-1..3-20261017.log and .out | 5500 MiB, 3375 slots, 0 evictions; outputs a / Paris / a | Not captured per repeat | Negative result; source and binary restored |
| NR-011 GET_ROWS output lifetime | dispatch-trace-5500-20261017.log; get-rows-output-lifetime-5500-20261017.log; get-rows-output-only-clean-5500-20261017.log | Original slot-map/GET_ROWS buffers aliased; output flag separated addresses and corrected sampled layer-1 IDs, but no-trace control exceeded 90 seconds with no semantic result | N/A | Negative result; alias mechanism confirmed; source and binary restored |
| NR-010 forced-copy lifetime | forced-copy-lifetime-build-20261017.log; forced-copy-lifetime-5500-1.log; forced-copy-lifetime-restore-build-20261017.log | Forced-copy destination protection build passed; first 5500 MiB run entered prolonged core-dump path and was terminated; no semantic result | N/A | Negative result; source and binary restored |
| NR-009 cache-bank probe | elia_cache_bank_probe.log; mul-mat-id-q2k.log | Q2_K [256,16,8], fixed slot permutation; max_abs 0; RMS 0; 0 exact mismatches; Q2_K harness 3/3 | N/A | Negative result; isolated artifact only; production unchanged |
| ELIA-EXP-005 route-ID handoff | runtime-trace-ids-5500.log and .out | Layer 1 callback experts [68,9,55,114,0,90,48,6] → slots [13,10,12,15,8,14,11,9]; CPU ids [13,10,12,15,13,14,11,11]; sampled source/bank checksums match | N/A | Confirmed route-ID handoff mismatch; isolated diagnostic; source restored |
| ELIA-EXP-006 repeats | get-rows-output-only-repeat-1-C1-5500-20261018.log; get-rows-output-only-repeat-2-C1-5500-20261018.log | Both exact repeats output a; each 666 hits; 1,254 misses; 0 evictions; prompt eval 1,621.47/1,685.46 ms | N/A | Supporting repeatability evidence; isolated only |
| ELIA-EXP-006 exact C4000 | get-rows-output-only-exact-C4000-20261018.log | C1 a; fit success; projected 14,728 MiB; 1,062 MiB free; host 14,727 MiB; 666 hits; 1,254 misses; 0 evictions | N/A | Supporting memory-safe isolated equivalence evidence |
| ELIA-EXP-006 batch4 C4000 | get-rows-output-only-batch4-C4000-20261018.log | C1 a; fit success; projected 14,730 MiB; 1,060 MiB free; host 14,729 MiB; 244 hits; 1,240 misses; 0 evictions | N/A | Supporting batch memory-safe isolated equivalence evidence |
| ELIA-EXP-006 fit-off | get-rows-output-only-batch4-fit-off-5500-20261018.log | C1 a; 244 hits; 1,240 misses; 0 evictions; 5,523 MiB context; 1,511.04 ms prompt; fit planner disabled | N/A | Supporting diagnostic; memory remains above planner target |
| ELIA-EXP-006 batch-4 | get-rows-output-only-batch4-0-20261018.log; get-rows-output-only-batch4-5500-20261018.log | C0 a; C1 a; C1 244 hits; 1,240 misses; 0 evictions; 5,523 MiB host context; 2.4768 MiB compute; fit warning observed | N/A | Supporting bounded batch evidence; operational warning remains |
| ELIA-EXP-006 GET_ROWS output lifetime | get-rows-output-only-C0-20261018.log; get-rows-output-only-C1-5500-20261018.log | C0 a; C1 a; 666 hits; 1,254 misses; 0 evictions; 5,523 MiB host context; prompt eval 1,738.58 ms | N/A | Positive isolated equivalence arm; production unchanged |
| NR-014 downstream route-ID copy | cont-slot-copy-C0-20261018.log; cont-slot-copy-C1-5500-20261018.log; cont-slot-copy-trace-C1-5500-20261018.log | C0 a; C1 Paris; final consumed ID remained duplicated | N/A | Negative result; isolated source restored before the succeeding output-lifetime arm |
| Qwen1.5 pager | artifact root benchmark stdout; see BR-002-pager-locality.md | Capacity 8 grouped: 90% hit rate; 192 evictions; 674,758,656 resident bytes; 1,349,517,312 bytes read | N/A | Observed storage-only mechanism |

## Provenance

- Qwen3 model: Qwen3-30B-A3B-Q2_K.gguf (SHA-256 still pending in
  Artifact_Manifest.md).
- Qwen1.5 model SHA-256:
  b24874870bc13c79b6656fd3b921d5480d9c019ff137eb36d5801a75f006bcf4.
- Qwen1.5 inventory SHA-256:
  14ea8ecfbbe9405f6e10bf5be1f456edefd918b15cf87ec9fb6537201f9db9b8.
- Python pager SHA-256:
  bfc615f7d501ff8a1d93cd04935b3f6ced9f3d34b107bb193c4e39598133b3e1.
- Benchmark pager SHA-256:
  4b5d2775d78c79b56555855e9fbe9d5e8880c7465fc671d04d44ca6c0ee227a9.
- Clean isolated C++ binary and source hashes are recorded in
  Artifact_Manifest.md.

The run index is a provenance map, not a substitute for a machine-readable
results bundle. That bundle remains planned.
