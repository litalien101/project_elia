# ELIA — Expert-Layered Inference Architecture roadmap

Each stage has a review gate. Do not begin later stages by assuming earlier
data contracts or privacy rules are settled.

## Project location

The only ELIA project/build root is `/srv/elia_ai/app` on the separate
Lightsail server. Keep this workspace's source, documentation, and experiments
there; do not recreate the former local `/srv/elia_ai` checkout.

## 0. Contract and benchmark design

- Confirm supported OSes, available CPU/RAM, likely data volume, languages,
  backup expectations, and the ELIA reference mark.
- Define synthetic memory questions and bounded decisions that matter to the
  owner. Specify what counts as a correct answer and safe refusal.
- Compare deterministic rules/search options and local ASR/TTS candidates on
  the actual target hardware before selecting dependencies.

- **Implemented baseline harness:** `python3 -m benchmark.run` scores 30 synthetic
  retrieval, correction, deletion, supported-math, and unsupported-math cases.
  It uses isolated temporary stores and reports retrieval recall@k and MRR.
  This measures only the deterministic prototype, not general language ability.

**Gate:** reviewed data scopes, threat/privacy assumptions, task set, and
resource budget.

## 1. Local memory kernel

- Implement an offline store, migrations, source-linked records, scopes, and a
  CLI for remember/search/explain/correct/forget/export. **Implemented in the
  first prototype:** explicit-note capture, source-linked correction history,
  lexical FTS5 retrieval, inspect/explain, confirmed deletion, JSON export,
  preview, and restore into an empty store.
- **Remaining acceptance:** owner uses the commands on Lightsail; verifies
  provenance/correction/deletion behavior and an export/restore round trip;
  reviews backup handling and recovery expectations before importing any
  personal archive.
- Keep all user data outside the source tree and Git.

**Gate:** pending owner use and review; implementation presence alone does not
prove the behaviors work as intended on the target server.

## 1a. Bounded math tutor

- **Implemented:** deterministic arithmetic and one-variable linear equations
  through `elia solve`, plus fixed patterns for fraction-of-quantity questions,
  ratio sharing, and one-unknown proportions. It uses bounded parsing, exact
  rational values, visible steps, and equation/proportion checks.
- **Boundary:** this does not turn saved reference text into general reasoning.
  It rejects nonlinear equations and notation outside its documented grammar.
- **Remaining acceptance:** owner reviews representative fraction and ratio
  examples on Lightsail; supported wording and refusal cases remain narrow and
  explicit rather than expanding toward arbitrary prose.

**Gate:** keep the supported inputs and refusal cases measurable; expand only
for demonstrated owner needs and explicit correctness checks.

## 2. Retrieval and safe compression

- Add versioned summaries with source links and a preview/rollback flow.
- Evaluate retrieval recall and unsupported claims before and after compaction.
- Introduce local embeddings only if lexical retrieval misses agreed test
  cases and CPU/RAM measurements fit the budget.

**Gate:** no tested summary loses its only source, and regression metrics meet
the baseline agreed in stage 0.

## 3. Bounded decision runtime

- Add explicit goals, policies, preconditions, allowlisted tools, and outcome
  records.
- Propose steps with evidence and ask before external effects.
- Benchmark deterministic planning on the owner's task set; measure where it
  fails rather than describing it as general intelligence.

**Gate:** actions are replayable/auditable, policy violations are rejected,
and approval cannot be skipped by a natural-language suggestion.

## 4. Opt-in app adapters

- Select one app with a documented, owner-approved API or export.
- Show the account, data scope, and retention behavior before connecting.
- Keep the memory core usable when the app is offline or disconnected.

**Gate:** revoke/delete/export behavior is demonstrated for the adapter.

## 5. Voice interface

- Prototype push-to-talk, transcript correction, and optional spoken output.
- Compare local ASR and TTS on supported languages and actual CPU hardware.
- Keep voice actions subject to the typed approval rules.

**Gate:** published latency, RAM, accuracy, and audio-retention measurements;
no audio transmission without explicit consent.

## 6. Shared ELIA identity

- Adopt the supplied exact mark and accessible variants.
- Inventory chatbox labels and icon consumers across the network.
- Update one application at a time under its own release and verification
  process.

**Gate:** each consumer uses the approved identity asset and has a rollback
path. No blanket rename before the consumer inventory.

### Proof-gap diagnosis (first bounded slice)

- **Implemented:** the command elia reason gaps runs a read-only backward
  search for ground queries that the forward reasoner reports as unknown. It
  reports minimal missing base-fact sets, existing rule/fact provenance,
  explicit depth/expansion/plan caps, and partial-search reasons. It never
  saves hypothetical facts.
- **Boundary:** predicates that are rule heads are not proposed as missing
  facts. Body-only variables are grounded over constants seen in the query,
  facts, and rules; because this is not a closed term domain, those results are
  marked partial. Missing rules, vocabulary mismatch, and false queries cannot
  be distinguished. This is rule-base debugging, not natural-language understanding.
- **Evaluation still open:** compare output to a brute-force oracle on small
  synthetic rule bases, including recursion, multiple paths, unbound body
  variables, and each resource cap; then evaluate held-out owner-authored
  cases before using results to guide memory capture.

## Proof-to-evidence investigation (first workflow slice)

- **Implemented:** `elia reason investigate` joins bounded proof-gap plans to
  local lexical memory. It returns up to three source-linked note leads per
  missing fact, checks at most eight distinct missing facts, clips note text,
  and never automatically adds a fact. Results include note creation/update
  times and source event IDs. Lexical similarity and provenance are explicitly
  not treated as proof of truth.
- **Boundary:** this is symbolic-query repair assistance, not natural-language
  translation. Conflicts, source reliability, and user confirmation remain
  human decisions. Timestamps do not verify truth, and top lexical hits may
  miss conflicting or stale notes. It uses the existing local FTS5 index; no
  model inference is added. Search latency and usefulness have not been
  measured on private user data.
- **Evaluation still open:** synthetic memory/rule cases should check correct
  gap-to-search mapping, source ID display, empty matches, cap behavior,
  conflicting notes, and zero knowledge-record changes. Then collect owner
  authored examples before changing the cap or adding automated mappings.

**Known methods:** backward proof-gap analysis and lexical full-text retrieval
are established techniques. The contribution here is their bounded,
source-linked, human-confirmed workflow in ELIA; no scientific novelty claim is
made.

## Temporary what-if proof overlay (first slice implemented)

- **Implemented:** `elia reason what-if QUERY --assume FACT` compares base
  answers with conditional answers from up to eight temporary ground facts.
  Proof traces use a distinct hypothesis node; no assumed fact is inserted in
  SQLite. The synthetic reasoning benchmark checks a two-rule conditional proof,
  a negative control, and unchanged persistent record counts.
- **Boundary:** this is hypothetical positive-Horn reasoning, not fact
  extraction, truth verification, or contradiction detection. The current rule
  language has no negation or integrity constraints. User-supplied assumptions
  remain unverified and must be inspected before any separate explicit add.
- **Evaluation still open:** add owner-authored scenarios and measure scaling
  across rule/fact counts and multi-assumption workloads. The feature is a
  composed reasoning workflow, not a claim of general intelligence or scientific
  novelty.

## Multi-AI evidence adjudication (first bounded slice implemented)

- **Implemented:** `elia reason review` accepts structured responses for a frozen
  reviewer roster. Every roster member must return `SUPPORTS` with an exact
  source substring; the roster must span at least three declared provider
  families. A valid contradiction marks the case disputed. Missing, unclear,
  invalid, or nonunanimous reviews do not select a premise. A selected claim is
  tested only through the temporary what-if overlay; no fact is saved.
- **Boundary:** ELIA does not yet discover or message Instance Manager/browser
  responders itself. The caller must dispatch the same non-sensitive excerpt
  to each reviewer and provide the response package. Exact quote membership
  is deterministic but does not prove
  semantic entailment; models can agree and still be wrong. Family labels are
  supplied by the caller. This is tentative source triage, not truth
  verification or general-language understanding.
- **Evaluation still open:** exercise actual Message Center replies with a
  frozen full roster, test stale/contradictory context and injection-like
  excerpts, then measure false tentative selections and abstention on held-out
  examples before considering any stronger status.

## Optional local model study

After deterministic baselines, measure a small quantized CPU model for tasks
that search and rules cannot handle. Keep it optional, record exact latency,
memory, and quality, and ensure ELIA remains useful with model inference
disabled. Do not download weights into this Git repository.


## 3a. Supervised model workbench (first slice implemented)

- **Implemented:** bounded work requests, separate planner/reviewer profiles, explicit send confirmation, structured output validation, private persistence, and owner approve/reject records.
- **Not implemented:** Instance Manager discovery/pairing, file inspection, code editing, command execution, scheduling, outcome-based learning, or self-modification.
- **Next gate:** connect an owner-authorized gateway endpoint through a reviewed credential path, evaluate synthetic planning/review tasks, and require human review before any separately scoped executor exists.


## 3b. Conversational cognition (first slice implemented)

- **Implemented:** authenticated chat enters the core CognitiveLoop for one structured model
  generation covering perception, evidence-checked affect appraisal, reflection,
  and reply. This replaces two serial model calls while keeping deterministic
  quote validation and session-state updates. Affect is short-lived, session-only, bounded per turn,
  decays toward baseline, and resets when chat is cleared.
- **Boundary:** this is text-based functional affect. It does not establish
  subjective experience, perceive nonverbal signals, read private memory, or
  take actions. User-emotion interpretation remains tentative.
- **Next gate:** owner-directed synthetic and conversational review should
  measure unsupported emotion inferences, evidence grounding, state
  consistency, useful clarifying questions, and added latency before adding
  perception channels or persistent goals.

## 2a. CPU-first hybrid reasoning (initial local substrate implemented)

- **Implemented:** offline `elia think` routing across exact math, explicit
  Horn-rule inference, and lexical retrieval of source-linked notes. Rule
  conclusions include proof provenance; missing proof is reported as unknown.
- **Not implemented:** arbitrary language-to-logic translation, negation,
  probabilities, a local language-model runtime, or GPT-level general
  understanding.
- **Initial symbolic benchmark:** `python3 -m benchmark.reasoning` passes six
  fixed synthetic cases for multi-step proof provenance, variable bindings,
  unknown answers, complete and budget-limited audit states, and alternative-
  proof output truncation. This is a smoke baseline, not
  a held-out evaluation or a measure of natural-language understanding.
- **Next experiments:** build held-out intent-routing and multi-step reasoning
  sets; compare retrieval and deterministic tools separately. A read-only host
  inventory found 2 logical CPUs and about 15 GiB RAM but no local model runtime
  or weights under `/srv/elia_ai` or `/opt`. Evaluate only an already-authorized
  quantized CPU model when a candidate is available; keep language-parsing
  results separate from logical proof correctness.

- **Implemented as an experimental CLI audit:** stable source-episode IDs,
  grouped fact/rule evidence, and read-only single/pair withholding with
  minimal failure sets per answer binding, surviving proofs, and explicit
  search budgets/coverage. The audit is limited to 32 candidate episodes and
  528 evaluations; the default budget is 128. See the README for use.
- **Partial synthetic evaluation (2026-10-15):** 22 isolated assertions now
  cover redundant facts, alternative rule paths, required rules, pair failures,
  unrelated sources, budget and source caps, legacy migration, rule-head shapes,
  persistence, negative controls, and audit read-only behavior. This exposed and
  fixed a rule-head deserialization defect. The private runtime database was not
  opened.
- **Full-cap profile (2026-10-15):** on 32 synthetic routes, all 528 candidate
  omissions were evaluated in three runs; median time was 0.6169 seconds on the
  2-logical-CPU Lightsail host. Coverage completed, while overall status remained
  incomplete because the 10-alternative-proof output cap was exceeded. Details
  and workload limits are in HANDOFF.md.
- **Evaluation gate still open:** assess broader workloads and language
  reasoning; this deterministic profile does not establish general intelligence.
- **Scientific boundary:** evidence withholding measures robustness to selected
  omissions, not truth. Provenance and Datalog have established prior art;
  novelty requires a literature review and controlled comparisons.

**Long-term target:** combine a compact local language model, source-aware
retrieval, symbolic rule search, deterministic math/tools, and outcome-based
feedback so CPU resources do more through complementary components. Achieving
GPT-level breadth is an aspiration to measure against held-out benchmarks,
not an established result or guaranteed endpoint.


### Predicate/arity candidate index (2026-10-15)

- **Implemented:** facts are indexed by `(predicate, arity)` in insertion order. Rule-body joins and final query enumeration use only compatible signatures, preserving proof provenance and answer order while avoiding irrelevant match attempts.
- **Measured synthetic effect:** on Lightsail, a generated fixture with 3,000 irrelevant facts and 40 decoy rules made the pre-index evaluator exhaust its 100,000 attempt budget and return `incomplete` in 7/7 asks. The indexed evaluator returned the valid proof in 15/15 asks with 2 attempts; median timing fell from 44.452 ms to 20.782 ms on the same workload.
- **Boundary:** this is an execution-index optimization for explicit Horn facts. It does not add natural-language parsing, new inference semantics, or general intelligence. Timings are not representative of private data or other workloads.
- **Next evaluation:** compare indexed and unindexed answers/proof order on held-out rule bases, then measure memory overhead and workloads with many facts sharing one signature.


### Selective rule-body join ordering (2026-10-15)

- **Implemented:** use the predicate/arity index to evaluate smaller compatible body relations first; restore original body order in stored premise traces.
- **Evidence:** the complete fixed synthetic reasoning benchmark remains 15/15, including provenance, what-if, review, audit, and index-scale cases.
- **Boundary:** this is a CPU execution-order optimization for positive Horn rules. It does not add language parsing or new inference semantics. Candidate-count sensitivity, intermediate-join memory, and held-out proof-order equivalence still need a dedicated benchmark.
- **Deferred:** proof-result caching remains deferred until fact/rule versioning and provenance-aware invalidation are explicit.


### Selective-join benchmark (2026-10-15)

Added a generated 1,000/10/1 relation case to the reasoning suite. It verifies that count-guided body ordering produces the exact result and declared premise provenance while leaving persistent records unchanged; the indexed run records 2,022 match attempts across two rounds. A baseline comparison and intermediate-memory profile remain future measurements.


### Selective-join controlled profile (2026-10-15)

A repeated isolated profile compared the preserved pre-ordering source with the current count-guided planner on the same generated store: 1,000 broad facts, 10 narrow facts, one marker, and one rule. Match attempts fell from 22,020 to 2,022; 15-run median latency fell from 24.586 ms to 8.226 ms, with nearest-rank p95 from 27.218 ms to 10.398 ms. Both versions returned the same proved answer and derived-fact count. This is workload-specific evidence; memory overhead and broader held-out workloads remain open.


### Held-out semantic differential (2026-10-15)

Added `benchmark/heldout_join.py` to compare the preserved pre-ordering source with the selective planner on 30 deterministic pure-Horn datasets and three queries per dataset. The latest run produced zero semantic/provenance/state mismatches across 90 comparisons; candidate attempts improved in all 90 comparisons and total attempts fell 276,798 to 273,036. The remaining 23 cases are a reminder that count-guided ordering is not universally faster. Answer-cap and larger-domain behavior remain open evaluation work.


### Bounded scaling profile (2026-10-15)

Measured fresh synthetic stores at 500, 1,000, 2,500, and 5,000 facts with three runs per scale. Peak RSS remained under 28 MB. The first three scales returned complete proofs with two match attempts; the 5,000-fact scale consistently stopped as `incomplete` at the configured MAX_FACTS boundary when the derived fact would exceed the limit. Larger workloads and private-data profiles remain out of scope until the cap policy is reviewed.


### Deterministic answer caps (2026-10-15)

- **Implemented:** collect bounded query candidates, sort by canonical conclusion and binding key, then apply `max_answers`; proofs stay attached to their selected answers.
- **Evidence:** new capped-answer case passes with valid provenance; the full fixed reasoning suite passes 17/17, and the held-out differential suite remains 90/90 with no state mismatches.
- **Boundary:** collecting before truncation can cost more CPU/RAM, but remains bounded by the existing fact, match, and answer limits.


### Query-plan diagnostics (2026-10-15)

- **Implemented:** optional `elia reason ask QUERY --diagnostics` reports deterministic rule order, indexed candidate estimates, and actual attempts.
- **Evidence:** synthetic integration confirms the selective atom is chosen first, estimates match the index, disabled output omits diagnostics, and the proof remains unchanged; the fixed reasoning suite passes 17/17.
- **Boundary:** diagnostics are observational and estimates can diverge from actual attempts under bindings. Output is bounded to the rules and joins evaluated for one query; no history is retained.

### Held-out recursive and edge-case suite (2026-10-15)

Added `benchmark/recursive_heldout.py`, an independent bounded positive-Horn
reference evaluator and eight fresh synthetic cases: a 14-edge recursive chain,
cycles, seeded recursion, duplicate facts, disconnected components, an empty
relation, a self-cycle, and canonical answer capping. Each case compares ELIA's
answers and status with the reference closure, validates every returned proof,
checks `search_complete`, and confirms facts, rules, and source counts remain
unchanged. The current run passes 8/8. This exercises finite recursive
semantics and provenance; it does not measure natural-language understanding or
establish GPT-level capability.

### Bounded goal planning (2026-10-15)

Connected AI responders repeatedly selected bounded forward planning as the next
capability after recursive validation. Added `elia/planning.py` with an isolated
STRIPS-style planner over temporary ground states. It accepts explicit
preconditions, add effects, and delete effects; optionally recomputes positive
Horn closure for each state; uses deterministic breadth-first search and
canonical state deduplication; and returns `found`, `no_plan`, or
`limit_reached` without mutating the persistent reasoning store. Hard ceilings
cover depth, expansions, actions, facts, and closure rounds. Returned plans
include ordered action steps, state traces, goals, and bounded diagnostics.

`benchmark/planning.py` passes 8/8 synthetic checks: a two-step plan, derived
goals, missing prerequisites, explicit depth limits, deleted-support freshness,
cycle termination, state isolation, and deterministic results under reordered
actions. Planning is feasibility within an explicit symbolic model; it is not
real-world execution, language understanding, or GPT-level intelligence.

### Bounded abductive diagnosis (2026-10-15)

After planning, connected AI responders converged on abductive diagnosis as the
next capability. Added `elia/abduction.py`, which searches only explicitly
declared, ground assumptions and reuses ELIA's temporary what-if prover for
verification and provenance. Candidate sets are ordered by cost and canonical
atom order; strict subsets prune redundant explanations. Optional forbidden
conjunctions reject inconsistent candidates. Hard bounds cover hypothesis count,
cost, candidate evaluations, and returned results. Results distinguish
`complete`, `no_explanation`, and `truncated`; assumptions never enter the
persistent store.

`benchmark/abduction.py` passes 8/8 synthetic checks: alternative minimal
explanations, proof validation, undeclared-goal rejection, constraint filtering,
superset pruning, candidate-limit reporting, already-proved empty assumptions,
and persistent-store isolation. Explanations are possible causes under the
encoded rules, not claims that the assumptions are true.

### Synchronized functional workspace (2026-10-15)

The connected AI design review converged on a bounded global-workspace and
replay loop as the best way to synchronize ELIA's functional cognitive layers.
Added `elia/workspace.py` with typed experience, motivation, episode, broadcast,
and replay records. A single-threaded coordinator validates inputs, ranks a
capacity-limited focus set, maps selected items to inference/planning/abduction/
reflection channels, and emits deterministic broadcasts. Append-only episodes
support bounded failure-first replay; replay explicitly reports that reasoning
rules and persistent knowledge were not mutated. Expiration, queue, workspace,
motivation, episode, and replay limits prevent unbounded growth.

`benchmark/workspace.py` passes 6/6 synthetic checks: capacity and salience
arbitration, deterministic ties, expiry, failure-first append-only replay,
input-order determinism, and malformed-input rejection. This is a functional
coordination architecture inspired by global-workspace ideas; it does not prove
subjective consciousness. The psychology labels are engineering analogies, not
validated claims about ELIA's inner experience.

### Certificate-guarded proof reuse (2026-10-15)

The connected AI review selected exact-snapshot proof reuse with adaptive routing
to improve useful reasoning per CPU-second. Added `elia/adaptive.py`, a bounded
wrapper around the existing reasoner. It fingerprints the complete fact/rule
snapshot, caches only complete `proved` or `unknown` reports, and structurally
validates every cached fact and inference proof before reuse. Hypothetical,
withheld-source, and diagnostics queries bypass the cache. Any fact or rule
change changes the snapshot key and forces ordinary inference. LRU eviction caps
entries; uncertainty always falls back to the base engine.

`benchmark/adaptive.py` passes 5/5 checks: cached answers and proofs match direct
inference, temporary hypotheses bypass reuse, snapshot mutation invalidates the
entry, bounded eviction works, and repeated queries hit the certificate cache.
The optimization changes execution speed only; it never treats a heuristic or
cache hit as new evidence.

### Backward relevance slicing (2026-10-15)

The adaptive path now asks the reasoner to compute a backward predicate slice
from the requested goal. Only rules whose heads can reach that goal, directly or
through recursively required body predicates, are evaluated; original database
order and proof provenance remain unchanged. The default reasoner behavior is
unchanged, and the adaptive wrapper uses the slice on cache misses and safe
fallbacks. This is a scheduling optimization, not a new source of evidence.

The adaptive benchmark now passes 6/6, including a decoy-rule case showing a
smaller evaluated rule set with identical answers and proofs. Exact-snapshot
certificate validation remains authoritative, and incomplete searches are never
relabelled as complete.

### Integrated cognitive loop (2026-10-15)

Added `elia/cognitive_loop.py` to connect the workspace coordinator with
adaptive inference, what-if analysis, abductive diagnosis, and bounded planning.
A typed `CognitiveCycle.v1` request is admitted as an experience, broadcast
through the bounded workspace, routed to one specialist, and recorded as an
append-only episode with an explicit outcome. Replay remains observational and
cannot mutate facts or rules. Each specialist keeps its own safety limits and
incomplete statuses.

`benchmark/cognitive_loop.py` passes 8/8 synthetic checks: query broadcast and
proof, adaptive reuse, diagnosis, planning, what-if isolation, append-only
replay, persistent-store preservation, and invalid-route rejection. This is a
coordination layer for functional cognition, not evidence of subjective
consciousness or general intelligence.

### Validator-gated outcome policy (2026-10-15)

Use verified outcomes to choose among existing valid strategies without
changing logical semantics. The bounded policy table reports evidence and keeps
a deterministic baseline for sparse or shifted data. Next work should connect
it to explicit cycle feedback only after independent validators are available.


### Exact bounded dead-end memoization (2026-10-15)

After connected browser review proposed nogood recording, added `elia/nogood.py`
and an optional planner integration. The first slice records only exact canonical
planning states under a hash of the goals, actions, and rules. A later identical
search can skip a state previously shown to be dead, while different planning
problems cannot share entries. The table is in-memory, LRU bounded to 500 entries,
and expires entries after 50 cycles. It is an optimization hint only: it never
changes facts, rules, sources, or a found plan, and eviction cannot change
semantics. `benchmark/nogood.py` covers hit behavior, namespace isolation, TTL
expiry, and preservation of a found plan.


### Structural planning skeleton reuse (2026-10-15)

The dead-end memoizer now lifts exact state keys across symmetry-equivalent
planning fixtures by canonicalizing constants across the full problem signature.
This is the safe first slice of the connected AI proposal for generalized proof
skeletons: it captures reusable structure without unsound variable-level
subsumption. A renamed-constant synthetic case hit the prior dead end with zero
new expansions; the original planning and cognitive-loop suites remained green.


### Shared proof-carrying subgoal graph (2026-10-15)

Added `elia/subgoals.py` and integrated it with `CognitiveLoop`. Complete
certificate-bearing results from query, diagnosis, what-if, and planning are
keyed by exact request and store context, bounded by entry and node limits, and
reused across cycles. Unknown and no-plan results may be reused only when their
context is identical; truncated or limit-reached results are rejected. The
cognitive-loop benchmark now passes 9/9, including cross-cycle planning reuse.


### Unified proof-planning dependency lattice (2026-10-15)

Added `elia/lattice.py` and `CognitiveLoop.process_batch`. Composite requests
now have a bounded DAG scheduler with deterministic topological order, cycle
rejection, depth limits, and per-node result visibility. The scheduler composes
the existing subgoal certificate graph rather than introducing a second source
of truth. `benchmark/lattice.py` passes 4/4 synthetic checks.


### Shared lattice certificate composition (2026-10-15)

The dependency lattice now performs content-addressed merging for identical
node payloads. Duplicate branches resolve once and receive deep-copied results,
while dependency metadata is attached per node. The merge is bounded and
deterministic; non-identical nodes retain normal execution.


### Counterfactual anti-certificate propagation (2026-10-15)

The lattice now turns dependency failures into transient anti-certificates.
Required-success descendants receive a deterministic blocked result with the
exact blocking node list; propagation is bounded by the lattice depth and node
caps. This is a scheduler optimization, not a logical negation claim, and it
never mutates persistent knowledge. The lattice benchmark passes 7/7 including
transitive propagation.


### Verified conditional policies (2026-10-15)

Implemented the first safe slice of the expanded-AI conditional-policy proposal.
Actions may declare finite observations and outcome transitions. ELIA recursively
verifies all branches under depth/node caps and returns a deterministic policy
 tree only when every branch reaches the goal and invariants hold.

### Counterfactual intervention optimization (2026-10-15)

Implemented the first safe slice of the convergent all-AI proposals for minimal
repair/frontier search. The `intervene` route evaluates only explicitly declared
fact additions, returns proof-backed deltas, enforces candidate/change/evaluation
caps, and distinguishes exhaustive optimum from bounded exhaustion.

### Critical support sensitivity (2026-10-15)

Implemented the strongest actionable proposal from the restarted all-AI
brainstorm. `support` performs bounded source-episode masking against complete
proofs and reports whether a conclusion has a single bottleneck or independent
support. It never writes facts, changes rules, or labels incomplete evaluations
as critical. Cognitive-loop verification now passes 10/10.

### Delete-relaxed goal analysis (2026-10-15)

Added a sound relaxed-reachability precheck that ignores deletes and follows
rules plus applicable action additions. Missing ground goal facts are rejected
only when the over-approximation cannot produce them. Planning remains bounded
and all dependent suites remain green.

### Preparsed rule execution (2026-10-15)

The planner now prepares Horn rules once per bounded request and passes the
parsed representation through each closure calculation. This is a
semantics-preserving CPU optimization; planning 11/11 and all dependent suites
remain green.

### Static predicate reachability (2026-10-15)

Added a sound pre-search fixed-point check for goal predicates. It rejects only
predicates that no initial fact, applicable action family, or rule chain can
produce, while leaving constant-level feasibility to normal search. The
planning benchmark passes 11/11.

### Causal action indexing (2026-10-15)

Added a bounded predicate index for applicable-action discovery. Unrelated
precondition predicates are excluded before full checks, while unconditional
actions remain visible. The optimization is deterministic and semantic-neutral;
the planning benchmark passes 10/10.

### Goal-gradient frontier ordering (2026-10-15)

Added a deterministic action-ordering heuristic that prioritizes direct goal
facts and relevant predicate progress while penalizing relevant deletions.
It changes traversal order only; limits, validation, and proof semantics remain
unchanged. The planning benchmark passes 9/9.

### Causal Retraction Shadows (2026-10-15)

Added a conservative first slice of the connected-AI CRS proposal. Exact
predicate dependency slicing projects only goal-relevant facts into a bounded
shadow key, and only no-applicable-action dead ends record shadows. Depth-bound
and incomplete states remain ineligible. The feature is advisory and transient;
planning semantics, proof validity, and persistent knowledge are unchanged.

### Topological Explosion Horizons (2026-10-15)

Added read-only lattice topology metrics inspired by the novelty brainstorm.
The scheduler computes connected components, density, cycle excess, and a
bounded explosion-risk signal before execution. No inference or plan result is
changed; a future separator policy requires independent stress benchmarks.
`benchmark/lattice.py` passes 8/8.


## Delivered: bounded policy validity envelopes (2026-10-15)

ELIA can enumerate a bounded set of explicit assumption worlds around a conditional policy, retain only worlds whose policy is fully verified, and emit deterministic minimal support sets plus explicit completeness and budget status. This makes policy robustness inspectable without weakening the existing proof contract. Future work can add envelope monitoring or localized repair only after preserving the same fail-closed certificate rules.


## Delivered: verified policy composition (2026-10-15)

PolicyEnvelope.v1 can now be used alongside bounded composition checks. ELIA verifies each component before comparing handoff requirements and cross-policy add/delete interference. Future work may add certified arbitration or portfolio switching only through a new product transition verifier; the current route deliberately rejects unresolved conflicts.


## Delivered: proof-carrying handoff contracts (2026-10-15)

Sequential policy transfer now has an explicit contract artifact. The verifier records required, guaranteed, missing, and forbidden facts with a completeness flag. It remains conservative and read-only; synthesis of repairs or autonomous switching requires a separate transition verifier.


## Delivered: observation-conditioned belief reconciliation (2026-10-15)

ELIA can now reason conservatively after partial or conflicting observations. It preserves multiple candidate states, verifies policy coverage per state, and distinguishes a universal continuation from a guarded multi-policy handoff or unresolved ambiguity.


## Delivered: three-valued envelope observation analysis (2026-10-15)

ELIA can now distinguish certified inclusion, certified exclusion, and unresolved envelope membership under partial observations. It reports candidate facts that would most directly resolve live supports while preserving fail-closed behavior for incomplete envelopes.


## Delivered: bounded observation strategy (2026-10-15)

The observation stack now includes three-valued envelope analysis plus deterministic probe planning. Probe recommendations use envelope support structure and costs to reduce ambiguity while preserving fail-closed behavior and explicit budget status.


## Delivered: proof-carrying avatar intent protocol (2026-10-15)

The first embodiment boundary is complete. ELIA can now emit safe, inspectable avatar intents with reasoning status, preconditions, allowed transitions, and fail-closed actions. A renderer, rig, voice layer, and sensor adapter can consume this contract without becoming part of the reasoning core.


### Online avatar boundary (2026-10-15)

The Lightsail server now runs `elia-web.service` on `127.0.0.1:8787` and Nginx on public port 80 for `elia.c3cloud.org`. `GET /` is a minimal public status page; `GET /health` reports service status; `POST /v1/avatar/intent` requires a bearer token stored owner-only in `/srv/elia_ai/data/elia-web.env`. The service exposes no memory database, private notes, provider credentials, or filesystem API. HTTPS is intentionally not enabled until the owner points DNS at `3.15.29.65`; then a certificate can be added and HTTP redirected to HTTPS.
\n
## 2b. Inspectable visual intelligence organism (new first slice)

- **Contract added:** `ThinkingGraph.v1` defines redacted structured nodes,
typed relationships, confidence, energy, regions, and inspectable artifacts.
- **Implemented demo transport:** snapshot, short-lived SSE stream, and
synthetic artifact endpoints. Demo data contains no private conversations or
credentials.
- **Renderer direction:** the body is an internal volumetric particle graph;
the human mesh is only a spatial guide. The first meaningful region is the
head's ThinkingGraph.
- **Next implementation:** connect owner-approved memory, evidence, hypothesis,
decision, and safety events; add semantic zoom and node selection that opens an
artifact viewer.

**Gate:** a selected particle must resolve to a structured node with a source
or explicit synthetic marker; no raw hidden chain-of-thought is displayed; no
edge leaves the guide volume; pending decisions remain visibly pending.

### Current sequencing decision

The humanoid renderer is temporarily removed from the active page. ELIA is
being built as inspectable regions first; the humanoid silhouette returns only
when those regions can be connected to real runtime state.
