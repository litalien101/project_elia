# ELIA — Expert-Layered Inference Architecture

The target sections below describe future architecture. The implemented first
prototype is narrower: an offline Python CLI for explicit user notes backed by
SQLite FTS5. It is not an assistant that reads applications, generates
language, or takes actions.

ELIA's sole source and build root is `/srv/elia_ai/app` on the separate
Lightsail server. The companion development workspace does not contain a local
ELIA checkout.

## Current prototype boundary

- `elia/` is the authoritative source for the Python 3.9+ command-line memory
  kernel; `bin/elia` is its launcher.
- Each note has a source event, scope, creation time, and SHA-256 content
  digest. Corrections create new source events and retain the prior evidence.
- Search uses SQLite FTS5. Results identify the source event and say the
  content is not independently verified. Owner-requested educational
  references can live in a separate `knowledge.*` scope; the v1 schema has no
  first-class author/source-type field, so those entries identify their
  preparation status and citations in their content.
- `elia solve` is a separate deterministic, standard-library math tool. It
  parses a bounded expression grammar (without Python evaluation), calculates
  exact rational arithmetic, shows operation steps, and solves/checks a single
  variable linear equation. It also recognizes three anchored word-problem
  forms for fraction-of-quantity, ratio sharing, and one-unknown proportions.
  It does not retrieve the educational memory card or use an inference
  provider. Unsupported wording, syntax, and nonlinear problems are rejected
  explicitly.
- Forget deletes a note, its correction chain, and its source events.
- JSON export includes the notes and provenance. Preview validates an export
  without writing; restore requires an empty store and explicit confirmation.
- The CLI runs from the Lightsail project tree; its database is private data
  under `/srv/elia_ai/data`. There is no listener, systemd service, model,
  connector, or speech component.

This is a first usable memory tool. It does not satisfy the later retrieval
quality, compression, planning, connector, or voice gates below.

## Data flow

```mermaid
flowchart LR
  A[User-approved input] --> B[Source event store]
  B --> C[Extracted assertions and summaries]
  C --> D[Search and retrieval]
  D --> E[Decision policy and bounded planner]
  E --> F[Explainable proposal]
  F -->|approval when needed| G[Scoped connector/tool]
  G --> H[Observed outcome]
  H --> B
  M[Microphone] --> N[Speech recognition]
  N --> O[Transcript preview and correction]
  O --> A
  E --> P[Text response]
  P --> Q[Speech synthesis]
  Q --> R[Speaker]
```

## Components

### 1. Capture and source records

Accept explicit user notes first. Later, add per-app adapters that request a
specific export or record only a user-approved conversation. Each input gets a
stable ID, timestamp, origin, scope, consent record, and a pointer to its
source. Keep raw imports in the local data directory, outside Git. Avoid
background capture and broad account scraping.

### 2. Memory store

Start with SQLite transactions and schema migrations. Store source events,
confirmed assertions, goals, procedures, decisions, and outcomes as distinct
record types. Initial search can use SQLite FTS5 plus recency and explicit
importance. Add local embeddings only if a benchmark proves lexical retrieval
misses useful matches.

Every derived assertion records source IDs, confidence, valid time, who or what
created it, and its review state. Conflicting assertions coexist until
resolved; newer evidence does not silently erase the older record.

### 3. Compression and retrieval

Compaction creates versioned summaries that link to covered source IDs. It
keeps dates, names, quantities, uncertainty, disagreement, and scope. Search
returns a small evidence bundle with citations and can fetch source details on
demand. A user can inspect, correct, reject, or delete a memory and its
derived summaries.

The compression benchmark should compare answerable held-out questions before
and after compaction. Track retrieval recall, unsupported claims, source
traceability, bytes per source event, and CPU time. Never optimize storage
ratio alone.

### 4. Decisions and actions

Represent goals, preconditions, rules, allowed tools, required approval, and
outcomes explicitly. Begin with a deterministic policy engine and a small
planner for bounded multi-step tasks. The planner returns its evidence, rule
IDs, assumptions, and proposed steps. A connector enforces allowlists and
permission checks independently of the planner.

Require confirmation for external effects such as sending, publishing, file
changes, or purchases. Log the decision and observed result without storing
credentials or unnecessary private payloads. A failed action must remain a
failed action; do not write its desired result back as if it succeeded.

An optional local CPU language model may later help parse natural-language
requests or draft explanations. Keep it behind an adapter. It may suggest
structured facts or plans, but the same provenance, validation, and approval
rules still apply. Do not make the core depend on model downloads or a GPU.

### 5. Voice

Speech recognition (audio to text) and speech synthesis (text to audio) are
separate adapters. Start with push-to-talk and a visible transcript that can
be corrected before an action. Read responses aloud only when enabled. Compare
local CPU engines with the user's actual hardware and languages; remote speech
services require separate explicit consent and must not be the default.

### 6. App and network adapters

Keep integrations outside the memory core. Each adapter declares which app,
account, records, and operations it can access. Use that app's supported API or
an owner-approved export. Do not read another project's databases or work
queues directly. Network identity can share a versioned name/mark asset and
accessibility label after consumer inventory and the reference glyph are
available.

## Privacy and recovery

- Provide local export, deletion, and backup/restore flows before importing
  large archives.
- Treat backups and original imports as sensitive; choose encryption and key
  storage after confirming the target OSes.
- Scope memories (personal, project, conversation) and retrieval by the active
  user's explicit context. Never mix users or workspaces implicitly.
- Keep credentials in the OS secret store, not the memory database or logs.
- Surface data age and allow a user to expire or review old derived memories.

## Open engineering choices

The target OS/hardware, implementation language, data volume, supported
languages, backup model, and reference glyph are not yet specified. Record
measurements before committing to an embedded model or speech stack.


## Conversational cognition (first slice)

The authenticated chat enters CognitiveLoop.process_conversation; the web
handler is an interface to this core cycle. Each turn uses one structured model generation for perception, appraisal, reflection, and reply instead of two serial model calls. The generation receives the current session affect and produces tentative user-state inference, an appraisal, a reflective choice, and the reply in that order. The application requires exact latest-turn evidence before applying appraisal changes, then updates the short-lived affect state deterministically. The current affect informs the reply; the validated new state informs subsequent turns. The bounded appraisal remains tied to progress toward the user's stated goal, novelty, unresolved questions, and credible risk. Casual greetings should receive a natural answer grounded in affect without a reflexive no-feelings disclaimer; direct questions about subjective experience still receive a clear account of the functional boundary.

AffectState.v1 contains valence, arousal, curiosity, concern, and confidence in
ELIA's current interpretation. Per-turn changes are bounded and decay toward a
neutral baseline with a 15-minute half-life. State is held only in the
authenticated web process's in-memory session, is not copied into long-term
memory, and is reset when the conversation is cleared. Conversation history
remains in browser memory. A service restart clears affect state.

CognitiveCycle.v1 returns the reply with a concise reflection summary and
current affect values; it does not expose private chain-of-thought. The model
receives only bounded chat history and current affect context. No memory store,
other application, tool, or external action is connected. The chat is text-only:
user emotion estimates can be wrong, and ELIA receives no facial, vocal, or
physiological signals. Functional affect does not establish human-like
subjective experience.

## Supervised model workbench (implemented first slice)

The optional `elia work` CLI stores bounded requests and proposals in a separate owner-only database under private ELIA data. The owner confirms each external model send. One configured model drafts a structured plan; another reviews it. Responses are validated and stored. Owner approval records a decision only; no file, shell, or external-action executor is connected. Model output is not promoted into memory or training data. Profiles use OpenAI-compatible HTTPS endpoints and environment variable names for credentials. They are not paired with the VS Code Instance Manager; that integration needs a separately reviewed authorization and transport design.


## Capability awareness

`elia/capabilities.py` is the canonical, implementation-based description of
current features and limits. `elia about` displays it, and the workbench
includes it in both planner and reviewer system prompts. This is grounded
self-description, not general self-awareness; update it when implementation
changes and do not let model-generated claims rewrite it.


## CPU-first hybrid reasoning (first implemented slice)

`elia think` routes one local question to one of three bounded mechanisms:
exact math solving, forward-chained Horn rules, or lexical retrieval of saved
notes. Math returns visible deterministic steps; rule answers carry source fact
and rule proof trees; note retrieval returns source-linked text without turning
a match into an unsupported conclusion. Unsupported or unproven questions
remain unknown.

The rule engine stores owner-entered ground facts and rules in a separate
owner-only `reasoning.sqlite3`. It has a small grammar, finite constants,
bounded rule/fact/search limits, and no negation or probabilities. The next
CPU-first combination can study a small quantized local language model for
intent parsing and explanation while keeping retrieval, symbolic proofs, and
math as independently checked tools. No model runtime or weights were added
by this change. This is a stepping stone toward the vision, not a claim of
GPT-equivalent understanding.


### Source episodes and resilience audit

The local rule store assigns every fact and rule to a stable source-episode
UUID. Several records can share one episode; duplicate facts and rules from
different episodes remain separate evidence records. Legacy source labels are
preserved during a transactional schema migration, with each old record given
its own episode because equal free-form labels do not establish common origin.

The read-only resilience audit runs the bounded reasoner against the full
store, then withholds single episodes and pairs. It reports per-answer-binding
minimal failure sets, alternative surviving proof trees, work counts, and
coverage. Candidate sources are capped at 32; evaluation work has an explicit
budget, and a truncated inventory, answer list, or inference run cannot be
reported as complete. Withheld evidence is filtered in memory and is never
deleted from the store. The audit tests dependence under omission; provenance
does not establish truth.
\n
## Visual intelligence layer (new first slice)

The interactive browser surface consumes `ThinkingGraph.v1`, documented in
`docs/THINKING_GRAPH.md`. The graph is separate from the memory and reasoning
stores: it is a redacted projection of structured state for visual inspection.
It contains node summaries, typed edges, confidence, energy, region, and
optional inspectable artifacts. Source records remain authoritative in the
memory/reasoning systems; the graph must not become an untraceable second
memory store.

The first transport is synthetic and bounded:

```text
GET /v1/thinking/snapshot
GET /v1/thinking/stream              (SSE event: thinking)
GET /v1/thinking/artifacts/{id}
```

The renderer uses the human mesh as an invisible volume guide and renders the
particle graph inside it. Spatially local edges prevent lines from escaping
the body. The next implementation gate is to replace demo snapshots with
owner-approved projections from real memory, reasoning, planning, and safety
events, while preserving redaction and approval rules.
