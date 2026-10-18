# NR-013 — Input/output flags on forced map copies do not restore C1

**Status:** Rejected as an operational fix

## Claim tested

Giving each forced slot-map copy both allocator input and output flags should
reserve stable storage and prevent aliasing, while leaving the host-weight copy
callback unchanged.

## Observed result

The isolated build completed. The C0 control completed successfully. The exact
5500 MiB C1 control failed in the CPU `GET_ROWS` kernel with:

```text
ggml/src/ggml-cpu/ops.cpp:5434: GGML_ASSERT(i01 >= 0 && i01 < ne01) failed
```

The flags changed allocator lifetime but did not preserve valid route IDs. No C1
output or equivalence result is valid for this arm.

## Disposition

Rejected. The next diagnostic must preserve the route-ID tensor through the
specific `GET_ROWS` to `MUL_MAT_ID` dependency rather than only changing the
source map copy lifetime.

The isolated experiment was restored to the clean baseline:

- `ggml-backend.cpp` SHA-256:
  `dd5d4bfe4cedd36d9f3f90e1a34f4e1a1ca8bf10fcd8f56642f58b927f9734b6`
- `llama-completion` SHA-256:
  `12a9c0fe58e7ebb1bc83eb7c27c06aab5436ed12e22983e605b39341e459d48a`

## Raw artifacts

- `forced-copy-input-output-build-20261018.log`
- `forced-copy-input-output-C0-20261018.log`
- `forced-copy-input-output-C1-5500-20261018.log`
