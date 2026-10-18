# NR-011 — GET_ROWS output protection is not yet an operational fix

**Status:** Rejected as an operational fix; alias mechanism confirmed

## Claim tested

Marking the MoE slot lookup result as a graph output will force the allocator to
keep it separate from the mutable slot-map source and remove stale route IDs.

## Observed result

The isolated dispatch trace showed the original defect directly: for every sampled
layer, the slot-map copy and `ffn_moe_slots` `GET_ROWS` destination had the same
data address. With the graph output flag, those addresses became distinct and the
layer-1 IDs changed to the expected `[13,10,12,15,8,14,11,9]`.

The no-trace 5500 MiB control did not finish within the 90-second budget. It
reached approximately 55% resident memory and continued repeated slot-map graph
copy activity. No semantic output or equivalence result is valid for this arm.

## Disposition

The address alias is confirmed as the immediate mechanism behind stale route IDs,
but this broad graph-output protection is not an acceptable implementation: it
changes allocator behavior and makes the control operationally too slow. The
production source and service were not changed; the isolated source and binary
were restored to clean hashes.

## Raw artifacts

- `dispatch-trace-5500-20261017.log`
- `get-rows-output-lifetime-5500-20261017.log`
- `get-rows-output-only-clean-5500-20261017.log`
- `final-clean-restore-build-20261018.log`
