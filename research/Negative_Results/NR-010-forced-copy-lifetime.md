# NR-010 — Forced-copy allocator lifetime patch is not a safe fix

**Status:** Rejected as a correctness fix

## Claim tested

Marking forced-copy scheduler destinations as `GGML_TENSOR_FLAG_INPUT` and
`GGML_TENSOR_FLAG_OUTPUT` when the scheduler has one copy will prevent allocator
reuse of the slot-map destination and remove stale route IDs.

## Isolated change

In the artifact-only `ggml-backend.cpp`, the copy-tensor protection condition was
changed from `sched->n_copies > 1` to
`sched->n_copies > 1 || ggml_backend_sched_tensor_force_copy(sched, src)`. The
source was rebuilt in `/srv/elia_ai/data/.elia-weight-residency-20261017` and
production was not touched.

## Result

The build completed successfully. The first exact 5500 MiB C1 invocation did not
complete: after more than two minutes it remained in a core-dump path with the
llama process holding approximately 38% of host memory. The diagnostic process
was terminated. No semantic output or equivalence result is valid for this arm.

The isolated source was restored from its dated backup and the clean binary was
rebuilt. The restored hashes are recorded in the artifact manifest.

## Disposition

This patch is rejected as a safe fix. It introduces a severe runtime failure before
reaching the equivalence measurement and does not explain or correct the confirmed
route-ID handoff mismatch. The stale-ID investigation remains focused on the
slot tensor's graph lifetime and backend placement.

## Raw artifacts

- `forced-copy-lifetime-build-20261017.log`
- `forced-copy-lifetime-5500-1.log`
- `forced-copy-lifetime-restore-build-20261017.log`
- `llama-src/ggml/src/ggml-backend.cpp.pre-forced-copy-lifetime-20261017`

All paths are under the isolated artifact root and are not production state.
