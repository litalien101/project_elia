# ThinkingGraph.v1

`ThinkingGraph.v1` is ELIA's (Expert-Layered Inference Architecture) inspectable visual contract. It connects the
interactive organism to structured runtime state. It is not a transcript of
hidden chain-of-thought and it does not claim consciousness.

## Snapshot

A snapshot contains:

- `schema`, `graphId`, `revision`, `generatedAt`, and `retention`
- `nodes`: structured cognitive state
- `edges`: typed relationships between nodes
- `capabilities.redactions`: information intentionally excluded
- `capabilities.inspectable`: information the UI may show

Each node has an `id`, `kind`, `region`, `label`, `status`, `confidence`,
`energy`, `updatedAt`, and optional `artifact`. Node labels are summaries,
not raw private reasoning. Every derived memory or evidence node must retain a
source reference in the owning memory system.

Supported first-slice kinds are `system`, `attention`, `question`, `memory`,
`evidence`, `hypothesis`, `decision`, and `constraint`. Supported edge kinds
are `routes`, `focuses`, `retrieves`, `supports`, `requests`, `informs`,
`proposes`, and `constrains`.

## Artifact inspection

An artifact is an inspectable visual representation associated with a node. Its
minimum fields are `id`, `kind`, `title`, `summary`, and ordered `frames`.
Frames can later reference an image, generated animation, simulation, or video
asset. The first demo uses synthetic frames only. Artifact playback must never
silently expose private transcripts, credentials, or unapproved source data.

## Transport

- `GET /v1/thinking/snapshot` returns one redacted snapshot.
- `GET /v1/thinking/stream` returns short-lived Server-Sent Events named
  `thinking`.
- `GET /v1/thinking/artifacts/{id}` returns the selected artifact.

The snapshot now includes live counts for the private memory store, source events, explicit reasoning facts/rules, and persisted reasoning traces. The trace endpoint retrieves only a previously recorded run; it does not execute a new query. Other graph nodes and their energies remain illustrative, and planning/safety are not live subsystems.

## Visual contract

The renderer uses the woman mesh only as a volumetric spatial guide. The
visible organism is made from particles and local connections. A user can zoom
from the whole-body silhouette into the head region, select a node, and open
its artifact. No particle may be positioned outside the guide volume, and
edges must be spatially local so they cannot create external spikes.

## Privacy and approval boundaries

The graph exposes structured summaries, source links, confidence, state, and
approved artifacts. It does not expose raw hidden reasoning, credentials,
private memory contents without an authorized source link, or unapproved
external actions. A decision node remains `awaiting_approval` until the normal
ELIA approval path records consent.

## Current build stage

The active browser renderer is graph-only: it displays the ThinkingGraph nodes
and typed edges without the humanoid guide mesh. This is intentional. The
humanoid will be rebuilt from completed regions after the thinking, memory,
planning, and safety regions have real contracts and live projections.

## ReasoningTrace.v1 first slice

`GET /v1/thinking/traces/reasoning?query=predicate(term)` returns a previously
recorded rule-engine run for that exact query. The hypothesis artifact route
`GET /v1/thinking/artifacts/artifact-hypothesis` retrieves the current approved
demo record. The service verifies the stored payload checksum before serving
it. It does not run the engine on a page request. If no matching record exists,
status is `unavailable`; a checksum mismatch is `trace_integrity_failed`.
The payload includes a structural proof, bounded counts, fact/rule IDs and
hashes, plus explicit limitations. It does not include raw private memory or
hidden chain-of-thought.

## Proposal-only demonstration

The recorded example asks: “May ELIA show a proposed avatar gesture as a
proposal?” Its two facts and one rule are synthetic and were explicitly
approved for this demonstration. The bounded rule engine derived
`may_present_proposal(wave_gesture)` and persisted the result with a SHA-256
integrity digest. The graph exposes that saved proof on the hypothesis node.
No avatar action ran, no private memory was read or changed, and this result
shows rule derivation only; it does not establish that a safety system enforces
the boundary. Planning remains proposal-only and safety enforcement is not
implemented by this demo.

`GET /v1/thinking/seed-proposal` reports the example as consumed and records its
scope. It is descriptive state, not an authorization or single-use enforcement
mechanism. Existing memories are not converted into facts.


## Independent demo proof check

The recorded synthetic hypothesis artifact now includes a transient
`ProofCheck.v1` result. A separate pure-Python checker validates the exact demo
query, the displayed fact hashes and evidence fingerprints, the rule bindings,
and each step in the proof tree. Its result includes a SHA-256 digest of the
exact artifact object it checked. The check runs only when that recorded demo
artifact is retrieved; it does not open a database, run inference, or save a
result.

`verified_derivation` means the displayed conclusion follows from the
displayed premises and rule. It does not mean those premises are true, the
sources are authentic, the safety boundary is enforced, or an action did or
did not occur. Unsupported, malformed, or over-limit proof shapes return
`rejected_or_incomplete`. No personal-memory data is read by this checker.
