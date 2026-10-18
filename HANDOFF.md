# ELIA — Expert-Layered Inference Architecture current handoff

Updated 2026-10-16 (ProofCheck.v1 added; older sections retain their original dated context).

## Authority and location

- The owner selected the separate Lightsail server as the only ELIA build and
  maintenance location: `/srv/elia_ai/app`.
- `/srv/elia_ai/app/elia` is the application source; `bin/elia` is the
  launcher. Private runtime data lives at `/srv/elia_ai/data` and is not part
  of this project tree.
- The companion development workspace's former `/srv/elia_ai` checkout has
  been removed. Do not recreate it. Its restricted recovery snapshot is on
  Lightsail; the coordination ledger and historical message records remain on
  the companion workspace and are not project source.
- A mode-`0600` snapshot of the retired checkout is retained at
  `/srv/elia_ai/local-checkout-before-authority-switch-20261015.tar.gz` for
  recovery only; it is not a build tree.

## Current implementation

The deployed source and README were checked against the companion checkout on
2026-10-15. The CLI, SQLite memory store, deterministic math tutor, README, and
launcher had matching SHA-256 hashes. The app directory was owner-restricted;
the private data directory had mode `0700`. The database and user notes were
not opened.

The project currently provides explicit-note capture, FTS5 search, provenance
and correction history, explain/correct/forget, JSON export/preview/restore,
and a bounded deterministic arithmetic and linear-equation tutor with three
fixed word-problem forms. It is not a general assistant and has no app
connectors, speech pipeline, general language reasoning, or action runtime.

Research packages for cognitive architecture and neuron-like self-organization
are stored separately under `/srv/elia_ai/unpacked`; their synthetic results
are not evidence of general intelligence and are not integrated into the CLI.

## Next owner gate

1. On Lightsail, validate the documented memory and math flows. Review provenance, correction, deletion, export/restore, and representative fraction/ratio examples without exposing private notes.
2. Inventory CPU, memory, storage/swap, installed runtimes and models, available owner-configured responders, access limits, and latency/privacy constraints. These facts are not yet established. Test only what is already configured; local-model and vector-store proposals remain hypotheses until resources are measured.
3. Build an owner-approved benchmark before broad-assistant changes. Start with about 30–50 cases covering paraphrases/ambiguity, multi-turn coreference, memory recall/update/forget/conflict, grounded questions from approved material, math tutor cases, out-of-scope questions, and allowed/denied tool actions. Scale toward roughly 200 cases if needed for wider coverage. Keep a held-out set and avoid private conversation data unless separately approved.
4. Measure task success, factuality and unsupported-claim rate, citation precision, appropriate abstention, context retention, intent/slot accuracy, valid tool selection and arguments, p50/p95 latency, peak CPU/RAM, and concurrency. Benchmark every available model under the same task and resource limits before choosing one.
5. Keep bounded work deterministic where possible: route math to the existing tutor and memory operations to the existing CLI. For language tasks, use a rule-first router, then an available authorized model for structured intent/slots with schema validation; ask a clarifying question when uncertain. Keep a hard per-turn context budget with rolling history/summary, and add entity tracking only if evaluation shows it helps.
6. Retrieve approved material with the existing search first, preserve provenance, cite supporting sources, and abstain when evidence is weak. Consider embeddings only if retrieval benchmarks show a gap and the measured server can support them. Expose tools through a small typed allowlist with validation and timeouts; use dry-run and owner confirmation for consequential side effects. Treat retrieved text and tool output as untrusted to reduce prompt-injection risk.
7. Progress from baseline → measured model/runtime selection → context and memory integration → grounded answers and tool routing → regression-gated limited deployment. Expand only when held-out results improve without safety, privacy, or resource regressions.

Advice from worker responders and Claude, Otter, Gemini, and Perplexity converges on resource inventory and evaluation first, followed by incremental orchestration around measured existing models and deterministic tools. The guidance supports useful bounded language capabilities; it does not establish GPT-level parity or general intelligence. Target tasks/languages, acceptable failure rates, and actual server/model capacity remain owner decisions or measurements.

### Responder-specific proposal to verify

Gemini suggested evaluating a quantized local model and vector store. No hardware or local model inventory was supplied, so compatibility, latency, and quality are unverified; measure the instance and current resources before considering that path. Embeddings or a new store should be adopted only if existing memory search misses the benchmark.


## Observed synthetic baseline (2026-10-15)

The first run of `python3 -m benchmark.run` reported 28/30 (93.33%):
correction 4/4, forgetting 2/2, supported math 7/8, unsupported-math
rejection 4/4, and retrieval 11/12 (recall@k 0.9167, MRR 0.9167). The
proportion math case was a benchmark-fixture mismatch: ELIA returned the
correct `x = 12` with visible cross-product steps, while the case expected a
shorter exact substring. The fixture now checks the actual explanatory line;
the benchmark was not rerun after this correction, so no adjusted score is
claimed.

The remaining retrieval miss asks for “battery replacement” while the saved
note says “battery should be replaced.” Current FTS search ANDs literal tokens
and does not stem terms. This is direct evidence of a lexical paraphrase gap,
not evidence about model reasoning. Keep this failure visible until a retrieval
change is designed and evaluated against a broader held-out set.

## Version-control status

As of this handoff, the companion checkout had no commits or configured remote.
Git was not installed on the Lightsail host, and no `.git` directory was
observed in the app tree. Do not claim a Git branch, clean worktree, or remote
history until version control is explicitly established and verified there.


## Supervised model workbench (2026-10-15)

Added `elia work` request tracking with separate planner and reviewer profiles, explicit per-request confirmation before model transmission, structured output validation, private persistence, and owner approve/reject records. The workbench is proposal-only: it does not inspect or modify files, execute commands, schedule tasks, or learn from outputs. Source: `elia/workbench.py` and the `work` commands in `elia/cli.py`; setup and data boundaries: `docs/MODEL_WORKBENCH.md`.

The provider adapter accepts configured OpenAI-compatible HTTPS endpoints (loopback HTTP for a local gateway) and reads credentials only from named environment variables. No provider profile or credential was configured or used during this change. The VS Code Instance Manager does not expose an inference route; direct manager discovery/pairing and secure delivery of an authorized gateway credential remain future integration work. No provider API calls were made.


## Capability awareness update (2026-10-15)

Added the canonical capability record in `elia/capabilities.py`, exposed it as
`./bin/elia about`, and included it in both planner and reviewer prompts.
Added one source-labeled note in the private `elia.capabilities` memory scope
without reading prior memories. The record states the implemented memory, math,
and supervised planning features and the current limits, including that ELIA
is not generally intelligent, has no autonomous file/action tools, and is not
automatically connected to the Instance Manager.


## CPU-first hybrid reasoning update (2026-10-15)

Implemented an offline reasoning substrate on Lightsail: `elia/reasoning.py`
stores explicit facts/rules with source labels and derives finite Horn-rule
closures with proof chains; `elia/cognitive.py` routes `elia think` across
supported math, explicit logic-query syntax, and lexical source-note retrieval.
The private runtime memory note was corrected to describe this capability and
its limits. The engine does not use or require a model API.

This is an initial combination of CPU-cheap symbolic inference, exact math,
and retrieval. It does not translate arbitrary language into logic and does not
achieve GPT-level breadth. Next: add held-out reasoning cases, measure the
actual CPU/runtime inventory, and evaluate an already-authorized quantized CPU
language model for language parsing while retaining inspectable proof and
evidence checks.


### Multi-source resilience audit (verified on bounded synthetic cases)

Added source episodes and a bounded read-only audit on the Lightsail CLI source.
Each fact/rule has a stable episode ID; repeated evidence can be stored as
separate records and grouped when it comes from the same original episode. A
transactional migration preserves legacy rows and assigns each legacy record
its own episode rather than inferring identity from matching labels.

During synthetic evaluation, fixed a rule-head deserialization defect that
allowed a derived fact to be counted without matching the queried predicate.
The corrected engine passed 22 isolated assertions covering inference,
redundant and jointly necessary sources, alternate proofs, budget exhaustion,
legacy migration, variable/constant/multi-term/zero-arity heads, negative
controls, persistence, audit read-only behavior, source compilation, unrelated-
source omission, and explicit source-cap coverage reporting. The tests used
fresh temporary databases; the configured runtime database was not opened. A
pre-fix source backup is retained beside `elia/reasoning.py`.

`elia reason resilience QUERY` recomputes the query after withholding individual
episodes and pairs, reports minimal failure sets for each baseline answer,
records alternate surviving proofs, and marks coverage incomplete if the
source cap, evaluation budget, answer cap, or inference limits prevent a
complete search. This does not modify stored facts/rules. Unrelated-source
omission and source-cap reporting passed these synthetic checks.

A full-cap synthetic profile used 32 independent routes (32 facts and 32 rules
grouped into 32 episodes) and evaluated all 528 single/pair omissions. Three
runs took 0.5984–0.6186 seconds (median 0.6169 seconds) on the Lightsail host
with Python 3.9.25, 2 logical CPUs, and 16170636 kB reported memory. Source and
combination coverage completed with no pairs pruned, and stored row counts were
unchanged. Each run still reported `incomplete` because distinct alternate
proofs exceeded the 10-proof display cap. This profile characterizes only this
synthetic workload and host; broader language reasoning remains unverified.

### Synthetic reasoning benchmark (2026-10-15)

Added `benchmark/reasoning.py` and `benchmark/reasoning_cases.jsonl`, run with
`PYTHONDONTWRITEBYTECODE=1 python3 -m benchmark.reasoning`. The fixed six-case
set passed 6/6 on Lightsail using isolated temporary stores. It checks a
multi-step Horn-rule proof against stored fact/rule provenance, variable query
bindings, the `unknown`-not-false distinction, complete and budget-limited
audits, and a 12-route case where all 78 candidate omissions complete while
proof-output truncation correctly leaves the overall audit status incomplete.
No inference semantics were changed and the configured runtime database was
not accessed. This is a smoke baseline, not a held-out or broad-language test.

A read-only host inventory found 2 logical CPUs and about 15 GiB RAM, but no
`ollama`/`llama` executable or model-weight files under `/srv/elia_ai` or
`/opt`. No model was downloaded or configured.

A separate report supplied by the owner described API/dashboard/classifier
components and test results that do not match this current CLI project; those
components and results are not claimed here. An earlier browser request
returned only search-status text; the later reasoning-benchmark request returned
advisory guidance. Groq/Free.ai responders were not present in the current
Message Center destination list. No credentials were read or sent.


## Multi-AI source-review adjudicator (2026-10-15)

Added `elia reason review`, a deterministic consumer for an externally
collected review package. It requires every rostered reviewer, exact quote
membership in the supplied excerpt, unanimous support, and at least three
declared provider families before selecting a claim. Any exact quoted
contradiction disputes the candidate; missing or unclear votes do not pass.
Selected claims go only into the existing hypothetical what-if overlay. The
adjudicator never mutates facts/rules/source episodes.

This code does not call the Message Center or discover active browser tabs; the
caller dispatches and collects responses. The current design review was sent to
all 13 destinations; 8 replied (Codex, three Copilot routes, Claude, Gemini,
Perplexity, and Otter). Five remain queued (four Copilot routes and Chat), and
are not counted as agreement. Advice varied on thresholds: some proposed
weighted/majority voting without calibration data, while Claude and Otter
favored unanimity and Codex/Gemini proposed other conservative quorum rules.
The selected first slice uses unanimity because all reviewers were requested and
an uncalibrated majority could hide dissent. Codex, Claude, Gemini, Perplexity,
and Otter explicitly warned that AI agreement is not truth; three Copilot
responses instead proposed weighted or majority admission. Provider-family
labels remain caller supplied, and a literal quote may still fail to entail the
claim.

Six synthetic cases cover unanimous tentative proof, contradiction veto,
missing reviewer, fabricated quote, unclear vote, and insufficient provider
families. No private runtime database or user note was accessed.

## Temporary what-if proof overlay (2026-10-15)

Added `elia reason what-if QUERY --assume FACT` as an ephemeral overlay on the
positive Horn evaluator. The overlay is capped at eight validated ground facts;
proof leaves for hypothetical facts are typed `hypothesis` and marked
`persistent: false`. The report separates base answers from new conditional
answers and says what assumptions were supplied. If the base search is
incomplete or answer-truncated, the report does not claim that conditional
answers are new. The feature does not write to the facts/rules tables. It cannot
detect contradictions or validate truth because the rule language has no
negation or integrity constraints. Browser
Claude suggested the staged-hypothesis direction; the implementation is an
ELIA-specific combination of standard hypothetical reasoning and provenance,
not a research novelty claim.

Two isolated benchmark cases cover a multi-step conditional proof and an
irrelevant-assumption negative control, including proof-node validation and
persistent-record checks. Re-run `PYTHONDONTWRITEBYTECODE=1 python3 -m
benchmark.reasoning` after implementation changes. No private runtime database
is needed for this benchmark.


## Predicate/arity index (2026-10-15)

The latest reasoning milestone adds an insertion-ordered `(predicate, arity)` fact index. The evaluator uses it for rule-body candidates and final query binding candidates, and reports `match_attempts` for bounded synthetic profiling. Claude and Gemini independently advised preserving per-signature insertion order, proof references, and snapshot behavior; no semantic change was intended.

Controlled generated profile on Lightsail: 3,000 irrelevant unary facts, 40 decoy rules, then one target fact and rule. Before source hash `86ff261e...`, 7/7 asks were `incomplete` after exhausting the 100,000 match-attempt budget; median 44.452 ms and nearest-rank p95 47.208 ms. After source hash `b9ec12ac...`, 15/15 asks were `proved`, with 2 match attempts; median 20.782 ms and nearest-rank p95 24.079 ms. Timings include SQLite reload and parsing but not fixture construction. The full synthetic reasoning benchmark passes 15/15, and the target proof retains fact/rule provenance. This profile is workload-specific; held-out semantics, memory overhead, and broad language reasoning remain unmeasured.


## Selective rule-body joins (2026-10-15)

After the predicate/arity index, five reloaded browser tabs were asked to compare selective body ordering with proof caching. Perplexity, Chat, and Gemini all recommended selective ordering first; Otter was still pending and Claude collection hit a coordinator consistency error. Their common concern was that caching needs exact fact/rule epochs and provenance invalidation.

Implemented on Lightsail: each rule body is evaluated from the smallest indexed candidate relation first, with deterministic position tie-breaking. Proof premise order is restored to the rule's declared order. The synthetic reasoning benchmark passes 15/15 after the change. No private runtime database was accessed. A dedicated held-out performance profile remains open; proof caching is intentionally not implemented.


## Selective-join benchmark (2026-10-15)

Added the sixteenth synthetic reasoning case, `selective_join_reduces_candidates`. It creates 1,000 broad facts, 10 narrow facts, one marker, and a three-body rule. The count-guided evaluator returns the single expected result, validates all three fact premises and the rule provenance, records 2,022 match attempts over two rounds, and leaves persistent records unchanged. The complete benchmark now passes 16/16. This case does not claim a baseline timing improvement; that profile remains open.


## Selective-join controlled profile (2026-10-15)

Using a fresh temporary SQLite store with 1,000 `wide` facts, 10 `narrow` facts, one `marker` fact, and `wide(X)&narrow(X)&marker(X) -> result(X)`, I compared the preserved pre-ordering source with the current planner over 15 asks per phase. Before ordering: `proved`, one answer, one derived fact, 22,020 match attempts, median 24.586 ms, nearest-rank p95 27.218 ms. After ordering: the same result and provenance, 2,022 attempts, median 8.226 ms, p95 10.398 ms. The source hash after restoration was `5daeb2b4818ffd9a70c...`; fixture creation was excluded and private runtime data was not accessed. This does not establish broad performance or intelligence.


## Held-out semantic differential (2026-10-15)

Added `benchmark/heldout_join.py`, which loads the preserved `elia/reasoning.py.pre-selective-20261015` reference and current source, generates 30 deterministic pure-Horn stores, and runs `out(X)`, `out2(X)`, and `dup(X)` with a 50-answer cap. It compares canonical answer/proof shapes, status, derived-fact counts, completeness, and pre/post store counts. Latest result: 90/90 comparisons matched, all stores remained unchanged, and candidate attempts improved in all 90 comparisons; total attempts were 276,798 versus 273,036, with median 3,111 versus 3,075. This validates semantics on a bounded held-out synthetic family; it does not prove broad correctness or intelligence.


## Bounded scaling profile (2026-10-15)

Added `benchmark/scaling_profile.py` using fresh child processes and three runs at each scale. Synthetic fact counts 500, 1,000, and 2,500 returned `proved` with one answer and two match attempts; query medians were 3.711 ms, 6.977 ms, and 17.909 ms. Peak RSS was 18,980 KB, 20,192 KB, and 23,096 KB respectively. At 5,000 facts, all runs returned `incomplete` with zero answers because the derived fact would exceed MAX_FACTS; peak RSS was 27,720 KB. This is the configured safety boundary, not a failure to conceal. No private runtime data was accessed.


## Deterministic answer caps (2026-10-15)

Browser review identified a correctness edge: join reordering could change which answers were visible when `max_answers` truncated discovery order. `elia/reasoning.py` now collects bounded candidates, sorts canonical conclusions with a binding-key tie-break, and slices afterward while retaining each proof. The new `canonical_answer_cap_order` case passes; the fixed reasoning benchmark now passes 17/17, and the 90-case held-out differential remains clean. Collection stays bounded by existing limits; no private runtime data was accessed.


## Read-only query-plan diagnostics (2026-10-15)

Browser consensus favored diagnostics before proof caching. Added an optional `--diagnostics` flag to `elia reason ask`. It reports each evaluated rule's deterministic join order, indexed candidate estimates, and actual candidate attempts; the default response shape is unchanged. A synthetic check with 20 broad facts and one selective fact reported order `[1, 0]`, estimates `[1, 20]`, and actual attempts `[1, 20]`, while the proof stayed `proved` and diagnostics were absent when disabled. The fixed benchmark passes 17/17.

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

### Latest milestone: outcome policy (2026-10-15)

`elia/outcome_policy.py` provides bounded advisory strategy ranking. Updates
require a unique decision ID and validator confirmation; invalid or duplicate
feedback is ignored. Sparse contexts retain the baseline. Benchmark result:
`PYTHONPATH=. python3 benchmark/outcome_policy.py` -> 6/6 passed.

Integration remains intentionally explicit: no automatic feedback is inferred
from user text, and this policy cannot establish facts or override proof checks.


### Latest milestone: exact dead-end memoization (2026-10-15)

Connected Gemini proposed bounded nogood recording. Implemented the safe first
slice in `elia/nogood.py` and `elia/planning.py`: exact-state dead ends are
remembered per problem signature and reused by `CognitiveLoop`. The table has
LRU and cycle-TTL limits; it is advisory and never persists or changes
knowledge. `PYTHONDONTWRITEBYTECODE=1 python3 benchmark/nogood.py` passed 5/5,
and a direct synthetic check preserved `no_plan` and `found` results while the
second identical dead-end query registered one nogood hit.


### Latest milestone: structural planning skeleton reuse (2026-10-15)

After a full connected-AI consultation, implemented the safe first slice of
proof/dead-end skeleton lifting. `elia/planning.py` canonicalizes constants
across initial facts, goals, actions, and rules, then uses that structural
signature with the bounded `NogoodTable`. Isomorphic renamed-constant problems
reuse exact dead ends; unrelated problems remain isolated. `benchmark.nogood`
now passes 6/6 including the renamed skeleton case, while planning and
cognitive-loop suites remain 8/8.


### Latest milestone: shared proof-carrying subgoal graph (2026-10-15)

Added `elia/subgoals.py` and wired it into `elia/cognitive_loop.py`. The graph
shares only complete results whose exact request and current fact/rule/source
context match. It covers query, diagnosis, what-if, and planning, with bounded
LRU entries and node metadata. The updated cognitive-loop benchmark passes 9/9,
including a second planning cycle served from a subgoal certificate.


### Latest milestone: dependency lattice batches (2026-10-15)

Implemented `elia/lattice.py` and `CognitiveLoop.process_batch` as the safe first
slice of the connected AI proposal for a unified proof-planning lattice.
Dependency DAGs are bounded, deterministic, cycle-safe, and reuse existing
subgoal certificates. `benchmark/lattice.py` passes 4/4; the existing cognitive
loop suite remains 9/9.


### Latest milestone: shared lattice certificate composition (2026-10-15)

Identical CognitiveBatch payloads now share one resolved certificate inside the
dependency lattice. Results are deep-copied and tagged `shared_certificate`;
per-node dependency metadata remains independent. `benchmark/lattice.py` passes
4/4 and the cognitive-loop suite remains 9/9.


### Latest milestone: counterfactual anti-certificates (2026-10-15)

Implemented the safe first slice of CACB in `elia/lattice.py`: required-success
dependencies emit `dependency_failure` anti-certificates and propagate blocked
status through downstream required edges. Optional dependencies still execute.
`benchmark/lattice.py` passes 7/7; cognitive-loop remains 9/9.


### Latest milestone: verified conditional policies (2026-10-15)

Added `elia/policy.py` and integrated the `policy` CognitiveLoop route. Policy
synthesis is read-only, finite-outcome, depth/node bounded, cycle-safe, and
returns `bounded_exhausted` or `no_policy` instead of an unverified policy.
Verification: policy 5/5, intervention 6/6, support 6/6, cognitive loop 12/12,
planning 11/11, nogood 7/7, lattice 8/8, reasoning exited successfully, and
Python compilation passed. This milestone came from the expanded all-AI
brainstorm; abstract refinement and sheaf lifting remain future candidates.

### Latest milestone: counterfactual intervention optimization (2026-10-15)

Added `elia/intervention.py` and integrated the `intervene` CognitiveLoop route.
Candidate subsets are evaluated in immutable hypothetical overlays and ranked by
cost, cardinality, and deterministic fact order. Verification: intervention
6/6, support sensitivity 6/6, cognitive loop 11/11, planning 11/11, nogood 7/7,
lattice 8/8, reasoning exited successfully, and Python compilation passed.
The design was selected from the full restarted all-AI brainstorm; broader
lemma synthesis and generalized interpolants remain future candidates.

### Latest milestone: critical support sensitivity (2026-10-15)

Added `elia/support_sensitivity.py` and a `CognitiveLoop` `support` route. The
route uses isolated `withheld_episode_ids` re-evaluations, bounded candidate
limits, and conservative UNKNOWN handling. Verification: support benchmark
6/6, cognitive loop 10/10, planning 11/11, nogood 7/7, lattice 8/8, reasoning
exited successfully, and Python compilation passed. The design came from the
restarted all-AI brainstorm; other returned proposals were retained for future
comparison rather than merged speculatively.

### Latest milestone: delete-relaxed goal analysis (2026-10-15)

`elia/planning.py` now computes a conservative delete-relaxed fact closure and
reports `relaxed_goal_fact_unreachable` when a ground goal cannot be produced
under that over-approximation. No valid plan is rejected by this check.
Verification: planning 11/11, nogood 7/7, cognitive loop 9/9, lattice 8/8,
reasoning exited successfully, and Python compilation passed.

### Latest milestone: preparsed rule execution (2026-10-15)

`elia/planning.py` now avoids reparsing Horn rules for every explored state by
preparing them once per request. Closure behavior and limits are unchanged.
Verification: planning 11/11, nogood 7/7, cognitive loop 9/9, lattice 8/8,
reasoning exited successfully, and Python compilation passed.

### Latest milestone: static predicate reachability (2026-10-15)

`elia/planning.py` now performs a conservative predicate-level reachability
precheck and reports `unreachable_goal_predicate` when it can prove that search
cannot produce a requested goal predicate. It preserves cached dead-end hits and
never rejects a predicate that is statically producible. Verification: planning
11/11, nogood 7/7, cognitive loop 9/9, lattice 8/8, reasoning exited
successfully, and Python compilation passed.

### Latest milestone: causal action indexing (2026-10-15)

`elia/planning.py` now uses a predicate-to-action index to reduce candidate
scans in large action sets. Existing full checks, goal-gradient ordering, and
bounds remain authoritative. Verification: planning 10/10, nogood 7/7,
cognitive loop 9/9, lattice 8/8, reasoning exited successfully, and Python
compilation passed.

### Latest milestone: goal-gradient frontier ordering (2026-10-15)

`elia/planning.py` now orders applicable actions by direct goal gain, relevant
frontier gain, regression penalty, and stable identity. This is a deterministic
speed optimization with no new evidence source. Verification: planning 9/9,
nogood 7/7, cognitive loop 9/9, lattice 8/8, reasoning exited successfully,
and Python compilation passed.

### Latest milestone: Causal Retraction Shadows (2026-10-15)

`elia/nogood.py` now exposes bounded shadow storage and `elia/planning.py`
projects goal-relevant predicates for conservative dead-end reuse. A shadow is
recorded only when no action is applicable, and it is tied to the complete
planning-problem namespace. Verification: `benchmark.nogood` 7/7,
`benchmark.cognitive_loop` 9/9, `benchmark.planning` 8/8, reasoning suite
passed, and Python compilation passed. No private runtime data was accessed.

### Latest milestone: Topological Explosion Horizons diagnostics (2026-10-15)

`DependencyLattice.topology()` now reports bounded graph-shape metrics and an
explosion-risk flag. The result is surfaced in `CognitiveBatch.v1` as read-only
diagnostics. No semantic pruning is enabled. Lattice benchmark passes 8/8 and
cognitive-loop remains 9/9.


## 2026-10-15 policy envelope handoff

Added `elia/validity_envelope.py` and the `CognitiveLoop` `kind="envelope"` route. It evaluates explicit assumption subsets through `elia.policy.synthesize`, returns minimal sufficient supports, and reports `complete`, `partial`, `bounded_exhausted`, or `no_valid_world`. `benchmark/envelope.py` passes 5/5. Existing policy, intervention, support, planning, nogood, cognitive-loop, lattice, and reasoning benchmarks pass; py_compile passes. No runtime data or provider configuration was changed.


## 2026-10-15 composition handoff

Added `elia/policy_composition.py`, `benchmark/composition.py`, and CognitiveLoop `kind="compose"`. Components are re-verified with the existing conditional-policy synthesizer. The route emits `compatible`, `conflict`, or `unverified_component`, with explicit handoff and effect-interference diagnostics. Composition benchmark: 4/4. Existing envelope, policy, intervention, support, planning, nogood, cognitive-loop, lattice, and reasoning suites remain green; py_compile passes. No runtime data or provider configuration changed.


## 2026-10-15 handoff contract handoff

Added `elia/policy_handoff.py`, `benchmark/handoff.py`, and CognitiveLoop `kind="handoff"`. The route returns `HandoffContract.v1` with verified, refuted, or unknown status and explicit missing/forbidden obligations. Handoff benchmark: 4/4. Composition, envelope, policy, intervention, support, planning, nogood, cognitive-loop, lattice, and reasoning suites remain green; py_compile passes. No runtime data or provider settings changed.


## 2026-10-15 reconciliation handoff

Added `elia/observation_reconcile.py`, `benchmark/reconcile.py`, and CognitiveLoop `kind="reconcile"`. The route filters bounded candidate states by declared observations and re-verifies policy coverage without writes or execution. Reconciliation benchmark: 4/4. Handoff, composition, envelope, policy, intervention, support, planning, nogood, cognitive-loop, lattice, and reasoning suites pass; py_compile passes. No runtime data or provider configuration changed.


## 2026-10-15 observation analysis handoff

Added `elia/observation_analysis.py`, `benchmark/observe.py`, and CognitiveLoop `kind="observe"`. The route returns explicit in/out/undecided verdicts and deterministic probe rankings. Observation benchmark: 4/4. Reconciliation, handoff, composition, envelope, policy, intervention, support, planning, nogood, cognitive-loop, lattice, and reasoning verification remains green; py_compile passes. No runtime data or provider settings changed.


## 2026-10-15 probe strategy handoff

Added `elia/observation_strategy.py`, `benchmark/strategy.py`, and CognitiveLoop `kind="probe"`. The route ranks observation atoms by bounded worst-case support reduction and cost. Strategy benchmark: 4/4. Observe, reconcile, handoff, composition, envelope, and policy benchmarks pass; py_compile passes. No runtime data or provider settings changed.


## 2026-10-15 avatar intent handoff

Added `elia/avatar_intent.py`, `benchmark/avatar.py`, and CognitiveLoop `kind="avatar"`. `AvatarIntent.v1` maps verified reasoning to allowed animation, unknown preconditions to observation requests, and uncertified or illegal transitions to safe stop. Avatar benchmark: 5/5. Existing strategy, observe, reconcile, handoff, composition, envelope, and policy benchmarks pass; py_compile passes. No 3D runtime, external service, or private data was changed.


### Online avatar boundary (2026-10-15)

The Lightsail server now runs `elia-web.service` on `127.0.0.1:8787` and Nginx on public port 80 for `elia.c3cloud.org`. `GET /` is a minimal public status page; `GET /health` reports service status; `POST /v1/avatar/intent` requires a bearer token stored owner-only in `/srv/elia_ai/data/elia-web.env`. The service exposes no memory database, private notes, provider credentials, or filesystem API. HTTPS is intentionally not enabled until the owner points DNS at `3.15.29.65`; then a certificate can be added and HTTP redirected to HTTPS.


## Independent synthetic proof check (2026-10-16)

Added `elia/proof_check.py`, a separate bounded structural checker for the
owner-approved synthetic `ReasoningTrace.v1` example. The recorded hypothesis
artifact now carries a transient `ProofCheck.v1` response. It checks the exact
demo query, query and fact hashes, fact evidence fingerprints, rule variable
bindings, and each proof-tree step. The response is bound to the exact artifact
object by SHA-256. It runs only for the canonical synthetic demo artifact; it
does not open a database, run inference, write a result, or inspect personal
memories.

Observed after deployment: `elia-web.service` is active, Python syntax
compilation passed, and a read-only localhost artifact request returned
`ReasoningTrace.v1` status `recorded` plus `ProofCheck.v1` status
`verified_derivation`. No test suite was run. A valid derivation does not prove
its premises are true, its source is authentic, a safety system enforces the
rule, or any real-world action occurred.


## Proof-check display follow-up (2026-10-16)

Updated the graph artifact inspector in avatar.js and landing.css to show a
plain-language message when the synthetic proof check reports
ProofCheck.v1/verified_derivation, with a nearby reminder that this does not
establish truth or safety enforcement. The status and reminder are inserted as
text, not interpreted markup. The active browser-visible JavaScript was fetched
over the local service and passed node --check; the API still returns
ProofCheck.v1/verified_derivation. The owner has not yet reviewed the visual
presentation in a browser.
