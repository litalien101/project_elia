# GET_ROWS output lifetime candidate patch

**Status:** Reviewable isolated candidate; not deployed

## Scope

The production ELIA app repository does not include the llama.cpp C++ source.
The candidate patch targets the isolated source copy at
/srv/elia_ai/data/.elia-weight-residency-20261017/llama-src/src/llama-graph.cpp.

The patch gives the MoE cache lookup result its own allocator lifetime with
ggml_set_output(lookup) and feeds that tensor directly to MUL_MAT_ID. It also
pins the lookup result to the cache backend before graph allocation. This
prevents the observed GET_ROWS destination/slot-map address alias.

## Evidence

The isolated candidate produced a for:

- exact C0 full residency and exact C1 at 5,500 MiB;
- two repeated exact C1 runs at 5,500 MiB;
- batch-4 C0 and C1 at 5,500 MiB;
- exact and batch-4 C1 at 4,000 MiB.

The 4,000 MiB arm passed the fit planner, projecting 14,728–14,730 MiB and
leaving 1,060–1,062 MiB free. The 5,000/5,500 MiB arms exceeded the planner's
requested free-memory margin.

## Limits

This is a source-review artifact, not a production change. The app service was
not restarted, the patch was not applied to the deployed runtime, and the
patch has not been published to the upstream repository. Broader workloads and
a full C++ build from the production source tree remain required before use.

The patch SHA-256 is recorded with the isolated artifact:
3ae02a1cf0243493fc260d73b6309d78af37f2daa36f16b761788fa67a93a31c.
