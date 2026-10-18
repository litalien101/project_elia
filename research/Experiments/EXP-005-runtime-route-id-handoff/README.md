# ELIA-EXP-005 — Runtime Route-ID Handoff

**Status:** completed diagnostic; confirmed production mismatch; fix not yet
implemented.

## Question

Does the production cache callback deliver the same expert-to-slot route IDs
that the consuming CPU `MUL_MAT_ID` graph operation reads?

## Protocol

An isolated diagnostic build enabled `ELIA_TRACE_MOE_OP` for one exact Qwen3
C1 control: 5500 MiB CPU cache, batch 1, seed 42, temperature 0, prompt
`The capital of France is`. The callback logged the routed expert IDs and
their slot-map values. The CPU `MUL_MAT_ID` kernel logged the IDs it consumed,
the tensor dimensions and strides, and a 4096-byte checksum of the selected
bank slice. The callback also logged source-versus-bank checksums for gate, up,
and down expert tensors.

## Observed result

For layer 1, the callback recorded:

```
experts = [68, 9, 55, 114, 0, 90, 48, 6]
slots   = [13, 10, 12, 15, 8, 14, 11, 9]
```

The consuming CPU operation recorded:

```
ids = [13, 10, 12, 15, 13, 14, 11, 11]
```

The fifth and eighth IDs are stale or duplicated: the expected slots are 8 and
9, but the operation reads 13 and 11. For the sampled layers, the callback
source and bank checksums matched for all three projection tensors, and the CPU
operation's selected bank checksum matched the callback bank checksum for the
first routed slot. The operation metadata was stable and expected:
Q2_K/Q3_K bank tensors with `ne=[2048,768,3375]` or
`[768,2048,3375]`, and `ids_ne=[8,1]`, `ids_nb=[4,32]`.

The run emitted `Paris`; it is a diagnostic run, not a quality result.

## Interpretation

The weight copy and generic Q2_K bank permutation are not the immediate failure
for this sampled operation. The production route-ID handoff or graph state
reuse is confirmed incorrect: a callback map and the consuming operation
disagree within one generation. This explains why stable slot identity can
remove run-to-run variation without restoring full-residency equivalence.

## Disposition

Confirmed blocker. Do not add tiered sketches or promote paged inference until
the route-ID handoff is corrected and a full-residency equivalence run passes.
The isolated trace changes were removed; clean source and binary hashes are
restored in the artifact manifest.


## Destination readback control

A follow-up callback-side readback compared the authoritative source map and
the actual backend destination at the routed expert indices immediately after
the synchronized copy. For layer 1 both were
[13,10,12,15,8,14,11,9]. The later consuming operation still read
[13,10,12,15,13,14,11,11]. This places the stale values after the callback
copy, during tensor lifetime, graph scheduling, or backend execution.

## Dispatch address trace

A follow-up isolated CPU-dispatch trace showed that the slot-map copy source and
the `ffn_moe_slots` GET_ROWS destination shared the same data address in the clean
path. The consuming MUL_MAT_ID operation read from that same address. Marking the
lookup result as a graph output separated the addresses and corrected the sampled
layer-1 IDs, but the resulting 5500 MiB run exceeded the 90-second control budget.
This confirms buffer aliasing as the immediate stale-ID mechanism while leaving
the efficient lifetime fix open.
