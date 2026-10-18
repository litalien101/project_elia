# BR-001 — Full Residency versus Paged Full Experts

**Status:** preliminary report; correctness failure prevents a quality claim.

## Results

| Configuration | Output observation | Prompt eval | Cache stats |
|---|---|---:|---|
| C0 full residency | `a` | 975.99 ms | not applicable |
| C1 4096 MiB, repeat 1 | `Paris` | 1539.85 ms | 653 hits / 1267 misses |
| C1 4096 MiB, repeat 2 | `a` | 1653.41 ms | 658 hits / 1262 misses |
| C1 384 MiB | divergent across runs | 56.27 s in one recorded run | 420 hits / 1500 misses; 1117 evictions |

The C1 output mismatch is the decisive result. One exact timed C1 4096 MiB
run recorded maximum RSS of 5,139,928 KiB (/usr/bin/time), with output
Paris, 658 cache hits, 1,262 misses, and 0 evictions. Later repeated 4096 MiB
runs recorded output variation but were not wrapped with /usr/bin/time, so
per-repeat RSS is still open. The 384 MiB run recorded 1,606,612 KiB maximum
RSS; that number is not interchangeable with the 4096 MiB configuration.

## Interpretation

The pager can bound residency and record transfer/eviction behavior. It has not
shown semantic equivalence. This report is a diagnostic baseline, not a speedup
or quality claim.
