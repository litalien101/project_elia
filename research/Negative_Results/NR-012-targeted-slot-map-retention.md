# NR-012 — Retaining forced slot-map copies is not a safe alias fix

**Status:** Rejected as an operational fix

## Claim tested

Marking only scheduler copies of forced slot maps as graph outputs should keep
those mutable residency maps alive while `GET_ROWS` writes its slot lookup
result, without retaining every slot lookup tensor.

## Isolated change

In `ggml/src/ggml-backend.cpp`, the scheduler set
`GGML_TENSOR_FLAG_OUTPUT` on a copy when the source was a forced-copy tensor and
`n_copies == 1`. The change was limited to the isolated diagnostic artifact and
left the production source and service untouched.

## Controls

- Build: `llama-build-cpu-paged-static` with the artifact-pinned Ninja/Zig toolchain.
- Model: Qwen3-30B-A3B-Q2_K artifact already present in the private diagnostic directory.
- Prompt: `The capital of France is`.
- C0: `--moe-cache-mib 0`.
- C1: `--moe-cache-mib 5500`, `-ngl 0 -lm mmap --lazy-mode off --no-warmup --verbose`.
- Both controls used deterministic sampling (`--temp 0 --seed 42`) and one generated token.

## Observed result

The isolated build completed. C0 exited successfully with maximum RSS
`10037244 KiB`. C1 failed in the CPU `GET_ROWS` kernel with:

```text
ggml/src/ggml-cpu/ops.cpp:5434: GGML_ASSERT(i01 >= 0 && i01 < ne01) failed
```

No C1 output or equivalence result is valid for this arm.

## Disposition

Rejected. Retaining the map copy globally changes allocator lifetime but does not
preserve the route-ID tensor and can expose invalid lookup IDs. The clean
isolated source and binary were restored:

- `ggml-backend.cpp` SHA-256:
  `dd5d4bfe4cedd36d9f3f90e1a34f4e1a1ca8bf10fcd8f56642f58b927f9734b6`
- `llama-completion` SHA-256:
  `12a9c0fe58e7ebb1bc83eb7c27c06aab5436ed12e22983e605b39341e459d48a`

## Raw artifacts

- `targeted-slot-map-retain-build-20261018.log`
- `targeted-slot-map-retain-restore-build-20261018.log`
- `targeted-slot-map-retain-C0-20261018.log`
- `targeted-slot-map-retain-C1-5500-20261018.log`
