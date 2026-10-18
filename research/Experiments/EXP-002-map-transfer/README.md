# ELIA-EXP-002 — Slot-Map Transfer Validation

**Status:** completed diagnostic; transfer mismatch rejected.

## Question

Does the slot map become corrupted while copied from the host source tensor to
the cache backend destination?

## Method

Under the exact validated 4096 MiB cache invocation, a temporary trace read the
destination slot map after backend synchronization and printed it beside the
authoritative source map for every layer-0 callback.

## Result

Six captured source/destination snapshots matched exactly, including changing
slot IDs. The run exercised the cache path, emitted `Paris`, and reported 664
hits and 1,256 misses. The transfer itself is not the observed corruption
point.

## Disposition

Reject “slot-map copy corrupts the map” as the primary explanation. Continue with
the cache-bank view and `MUL_MAT_ID` execution comparison. That comparison is now supplemented by ELIA-EXP-005, which observes stale/duplicated route IDs at the consuming operation.
