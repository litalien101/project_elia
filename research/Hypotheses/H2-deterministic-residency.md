# H2 — Deterministic Residency Equivalence

**Status:** open prerequisite; current C1 path has not passed.

## Claim

When the same full expert values are used, bounded residency must produce the
same observable result as full residency for a fixed input, seed, and runtime
configuration. Residency management must not change model semantics.

## Gate

- source and destination slot maps agree;
- cache-bank bytes equal the selected source expert slices;
- controlled `MUL_MAT_ID` output agrees with the full expert view;
- repeated end-to-end runs are deterministic and match C0.

## Current evidence

The exact-baseline post-copy trace observed source/destination slot-map equality
for every captured layer-0 callback. Cache-bank byte verification also found no
mismatches in the recorded slices. End-to-end paged output remains divergent and
nondeterministic. EXP-005 then showed a stale/duplicated route-ID handoff into
MUL_MAT_ID, and the dispatch trace localized the immediate mechanism to aliasing
between the slot-map copy and the GET_ROWS lookup destination. The remaining open
gate is an efficient non-aliasing lifetime/backend fix followed by full-residency
equivalence. See [ELIA-EXP-005](../Experiments/EXP-005-runtime-route-id-handoff/README.md)
and [NR-011](../Negative_Results/NR-011-get-rows-output-lifetime.md).

## Falsification

Any reproducible mismatch in the controlled full-expert-equivalent path falsifies
the implementation of the current residency design, not the general idea of
hierarchical materialization.
