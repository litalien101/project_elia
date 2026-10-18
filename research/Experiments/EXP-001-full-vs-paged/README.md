# ELIA-EXP-001 — Full Residency versus Paged Full Experts

**Status:** incomplete; C1 correctness gate failed.

## Question

Can the isolated CPU pager run the same full expert values within a bounded
residency budget without changing output?

## Configuration

Model: `Qwen3-30B-A3B-Q2_K.gguf` (11,258,609,600 bytes). Runtime: two CPU
threads, batch 1, context 256, seed 42, temperature 0, mmap weights, warm-up
disabled, 4096 MiB cache arm. Full residency used `--moe-cache-mib 0`.

## Observed results

| Arm | Output | Prompt evaluation | Cache evidence |
|---|---|---:|---|
| C0 full residency | `a` | 975.99 ms in the recorded baseline | no cache |
| C1 paged repeat 1 | `Paris` | 1539.85 ms | 653 hits / 1267 misses |
| C1 paged repeat 2 | `a` | 1653.41 ms | 658 hits / 1262 misses |

The two C1 runs used identical declared settings but produced different outputs.
The current C1 result therefore fails deterministic equivalence. Peak RSS was
not captured for these exact 4096 MiB runs and must not be inferred from the
cache budget.

A separate 384 MiB run recorded 1,606,612 KiB maximum RSS, 420 hits, 1,500
misses, 1,117 evictions, and 2,580,480,000 advised bytes, but it also failed
output correctness and is not a quality result.

## Disposition

Blocked at H2/G3. Do not use this experiment to claim quality preservation.

## Artifacts

See `measurements-cpu-paged/clean-valid-repeat-4096-*.log` and the clean build
hashes in [Artifact Manifest](../../Artifact_Manifest.md).
