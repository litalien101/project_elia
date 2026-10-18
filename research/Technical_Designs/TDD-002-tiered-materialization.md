# TDD-002 — Tiered Expert Materialization

**Status:** design; blocked until H2/G3 passes.

## Tiers

| Tier | Representation | Role |
|---|---|---|
| 0 | Router identity, centroid, metadata | route and confidence prior |
| 1 | Expert sketch | cheap approximate response |
| 2 | Compressed expert | higher-fidelity response |
| 3 | Full expert | correctness fallback |

## Promotion policy

The runtime executes the lowest tier whose declared error estimate is within the
current budget. Low confidence, an out-of-distribution route, or a failed
validation promotes the request. Every promotion records the reason and cost.

## Safety

No tier may be called quality-preserving until compared with C0 on held-out data.
Quantized block alignment and tensor shape are part of the representation
contract; arbitrary byte truncation or zeroing is prohibited.
