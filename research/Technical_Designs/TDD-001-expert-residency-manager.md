# TDD-001 — Expert Residency Manager

**Status:** design; current implementation is a prototype and has an open
correctness gate.

## Responsibility

Maintain per-layer expert residency, slot maps, cache-bank views, admission,
eviction, and observability while preserving the source tensor semantics.

## Invariants

- Every resident slot maps to exactly one `(layer, expert)` key.
- A slot map is updated only after the corresponding bank bytes are available.
- A generation observes a coherent map and bank snapshot.
- Eviction cannot remove an expert still referenced by an executing graph.
- Full-residency fallback remains available.

## Interfaces

`route(layer, expert_ids) -> residency_plan`  
`materialize(plan) -> coherent_snapshot`  
`execute(snapshot, activations) -> output`  
`record(snapshot, bytes, latency, promotions, failures)`

The current Python prototype (elia/weight_pager.py) is a synchronous,
storage-only pread pager with bounded LRU slots; it does not invoke inference
or expose a callback. The isolated C++ C1 diagnosis uses a callback-driven cache
and bounded LRU inside the llama.cpp fork, but remains correctness-blocked and
is not the production service. The future Expert Residency Manager must make
callback state ownership and snapshot lifetime explicit.
