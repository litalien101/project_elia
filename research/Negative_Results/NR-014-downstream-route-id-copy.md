# NR-014 — Downstream route-ID copy does not repair GET_ROWS aliasing

**Status:** Rejected as a correctness fix

## Claim tested

Copying the result of GET_ROWS with ggml_cont before MUL_MAT_ID should
separate route IDs from the mutable slot-map storage and restore paged
full-residency equivalence.

## Observed result

The isolated build completed. The exact C0 control with no MoE cache produced
'a'. The exact C1 control with --moe-cache-mib 5500 produced 'Paris', while
the CPU trace still showed the final route ID duplicated as '11'. The copy
therefore copied the already-corrupted GET_ROWS result and did not repair the
source/destination alias.

## Disposition

Rejected. The immediate lifetime boundary is the GET_ROWS destination allocation
itself. The succeeding isolated arm retained only that GET_ROWS result as a
graph output and restored the expected C1 token; see the next lab entry and run
index row.

## Raw artifacts

- cont-slot-copy-C0-20261018.log
- cont-slot-copy-C1-5500-20261018.log
- cont-slot-copy-trace-C1-5500-20261018.log
- llama-graph.cpp.pre-cont-slot-copy-20261018
