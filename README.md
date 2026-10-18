# ELIA — Expert-Layered Inference Architecture

ELIA is a local-first assistant project: a private memory and decision system
intended to work across the user's applications, with optional speech input
and output. Its first runtime is a local memory CLI; the broader assistant and
application integrations remain planned work.

The goal is to make routine decisions and actions from user-approved,
source-linked memory without requiring a cloud model or GPU. The design keeps
the original evidence, makes derived memories inspectable, and asks before an
action with external effects. A deterministic system can be dependable in a
bounded domain. Memory compression by itself will not create broad,
LLM-equivalent reasoning; an optional local CPU model may be evaluated for
language tasks after a baseline exists.

## Project location

This Lightsail project tree is ELIA's sole source and build location:
`/srv/elia_ai/app`. The Python source is in `elia/`, the launcher is
`bin/elia`, and private runtime data is kept separately in
`/srv/elia_ai/data`. Do not create or use a local `/srv/elia_ai` checkout on
the companion development workspace.

## Start here

- [Vision](VISION.md): user goal and success boundaries.
- [Architecture](ARCHITECTURE.md): components, data flow, privacy, and decision
  boundaries.
- [Memory model](docs/MEMORY_MODEL.md): source records, assertions, provenance,
  and safe compaction.
- [Voice](docs/VOICE.md): separate speech recognition and speech synthesis
  paths, with CPU-first evaluation criteria.
- [Network identity](docs/NETWORK_IDENTITY.md): how to introduce ELIA across
  apps while preserving the exact reference mark when it becomes available.
- [Existing work inventory](docs/EXISTING_WORK.md): current memory and voice
  implementations found in `/srv`.
- [Roadmap](ROADMAP.md): incremental milestones and acceptance evidence.
- [ThinkingGraph.v1](docs/THINKING_GRAPH.md): the inspectable visual intelligence graph and artifact contract.
- [Inference design](docs/INFERENCE_DESIGN.md): deterministic-first routing and fast repository mapping for bounded model context.
- [Decisions](DECISIONS.md): settled constraints and open inputs.

## First runtime: local memory CLI

The first ELIA runtime is a CPU-first, offline command-line memory notebook.
It accepts notes the owner explicitly supplies and, when requested, can hold
source-cited educational reference cards in a separate `knowledge.*` scope.
It does not read app accounts or chat histories, call an inference provider,
listen to a microphone, or take external actions. `elia think` now routes
locally among the exact math tutor, explicit symbolic rules, and lexical memory
evidence. It cannot infer arbitrary natural-language meaning.

The canonical Python source is in `elia/`. It uses only Python's standard
library and SQLite FTS5. To use it from this checkout:

```sh
./bin/elia remember --scope personal --tag preference
./bin/elia search "short answers"
./bin/elia explain MEMORY_ID
./bin/elia correct MEMORY_ID
./bin/elia forget MEMORY_ID
./bin/elia export --out "$HOME/elia-backup.json"
./bin/elia import "$HOME/elia-backup.json" --preview
./bin/elia restore "$HOME/elia-backup.json"
```

ELIA also includes a small deterministic math tutor that does not open the
memory database or use a model:

```sh
./bin/elia solve '3/4 + 25%'
./bin/elia solve '2x + 3 = 11'
./bin/elia solve 'What is 3/4 of 20?'
./bin/elia solve 'Split 25 in the ratio 2:3'
./bin/elia solve '2:3 = 8:x'
printf '%s\n' '-3 + 2' | ./bin/elia solve -
```

Quote expressions containing spaces; `-` reads up to 256 characters from
standard input. For an expression that starts with a minus sign, use stdin or
place `--` before the expression. Implicit multiplication such as `2x` and
`2(x+1)` is supported. After `/`, write `*` explicitly when multiplication
follows, for example `6/2*(x+1)`. Division by an expression containing `x` is
unsupported. Powers and other notation are not supported.

It shows the arithmetic operations it applies, uses exact fractions for
decimal and percent input, and checks a solved linear equation by substitution.
Percent signs apply to the number immediately before them (`10%` means `1/10`);
they do not use context-dependent calculator rules. For example,
`100 + 10%` means `100 + 0.1`.
Three anchored word-problem forms are supported: `3/4 of 20` (also
`25% of 80`), `split 25 in the ratio 2:3`, and a one-unknown proportion such
as `2:3 = 8:x`. The tutor shows the part/whole arithmetic, ratio shares, or
cross-product check. Fraction-of quantities and ratio totals must be
non-negative; ratio parts and known proportion values must be positive. These
are fixed sentence patterns, not general natural-language understanding.
Units, mixed-number phrasing, and unrecognized word problems are unsupported.
The supported equation subset is one variable (`x`), parentheses, and linear
arithmetic with `+`, `-`, `*`, and `/`. It reports identity equations and
contradictions. It rejects nonlinear equations, powers, units, inequalities,
and other unsupported notation. This is a bounded calculator/tutor; the separate `elia think` router can
combine it with local rule proofs and memory retrieval, but it is not a
general-purpose language reasoner.

For scripts, `remember -` and `correct MEMORY_ID -` read the note from standard
input. Avoid putting private note text directly in command arguments, where a
shell history or process listing might retain it. Search results and `explain`
intentionally display note content.

The default local data location follows `XDG_DATA_HOME` or
`~/.local/share/elia`; set `ELIA_HOME` to choose another private directory.
ELIA refuses data directories or database files that are accessible to group
or other users. Exports are sensitive plain JSON: a new file is created with
owner-only permissions, and existing files are never overwritten. Restore is
limited to an empty store and asks for confirmation. Forget removes the note
and provenance from the active database; separately saved exports and
filesystem or cloud snapshots are outside that deletion.

The runtime is an interactive CLI, not a daemon or public service. This
Lightsail project tree is the source/build location. No private notes, database
files, backups, model weights, recordings, or transcripts belong in the source
tree or Git.

This is an early CPU-first hybrid foundation, not the complete vision. General
natural-language understanding, local language-model reasoning, voice, app
connectors, automatic capture, and external actions have not been implemented.
Review [Roadmap](ROADMAP.md) for the next gates.

The requested ELIA glyph is not available in the attached files that were
provided with the handoff. Until the reference image is added, documentation
uses the accessible spelling `ELIA`; it does not approximate the three-line E,
curved L, and inverted-v A mark.

## Synthetic deterministic baseline

Run from the project root with `python3 -m benchmark.run`. The 30 synthetic
cases cover lexical memory retrieval, correction history, deletion, supported
deterministic math, and rejection of unsupported math inputs. Each memory
case uses an isolated temporary SQLite store; the runner never opens
`/srv/elia_ai/data`. The JSON report includes category accuracy, retrieval
recall@k, and mean reciprocal rank. Any failed case makes the command exit
nonzero.

This memory/math benchmark does not measure the local rule engine. For that,
run `PYTHONDONTWRITEBYTECODE=1 python3 -m benchmark.reasoning`. Its fifteen fixed
synthetic cases cover proof provenance, variable bindings, unknown answers,
bounded audits, temporary what-if proofs, multi-AI evidence adjudication, and a
large irrelevant-fact workload for the predicate/arity index. The current run
passed 15/15, but this remains a fixed synthetic set, not a held-out evaluation.
Neither benchmark measures general natural-language understanding, model
quality, voice, planning, or GPT-level capability. Keep future held-out cases
separate from these examples. See [benchmark/README.md](benchmark/README.md).


## Current capabilities and limits

Run `./bin/elia about` for ELIA's implementation-based self-description. The same canonical capability record is included in workbench planning and review prompts, so models are told what ELIA can do and where she must not overclaim.

## Supervised model workbench

ELIA can store bounded work requests, ask one configured model for a plan, ask another to review it, and record the owner's approve/reject decision. It is proposal-only: it cannot inspect or change files, run commands, or apply plans. See [docs/MODEL_WORKBENCH.md](docs/MODEL_WORKBENCH.md) for setup and limits. Provider profiles are not yet discovered from the VS Code Instance Manager; an authorized OpenAI-compatible endpoint and protected credential environment must be configured separately.

The inference planner adds read-only `repo-map`, `repo-select`, `repo-bundle`, and `infer-plan` commands. It maps an explicitly supplied repository root, ranks current non-sensitive files from path and authority metadata, reads only a bounded UTF-8 source bundle, and refuses oversized or unsafe evidence instead of silently truncating it. It does not edit a repository, run commands, or claim full codebase understanding.


## CPU-first local reasoning (first slice)

`./bin/elia think QUESTION` is an offline router. It sends supported arithmetic
to the exact math tutor, predicate queries to the symbolic rule engine, and
ordinary questions to lexical memory search. For memory matches it shows the
source text rather than inventing a synthesized answer. If no path finds
evidence, it reports unknown. Use `./bin/elia think -` to provide a question
through stdin.

The rule store is separate from personal notes in
`/srv/elia_ai/data/reasoning.sqlite3`. Add explicit facts and inference rules,
then query them:

```sh
./bin/elia reason add-fact 'parent(alex,sam)' --source 'owner-provided example'
./bin/elia reason add-fact 'parent(sam,lee)' --source 'owner-provided example'
./bin/elia reason add-rule 'parent(X,Y) & parent(Y,Z) -> grandparent(X,Z)' --source 'two parent links imply a grandparent link'
./bin/elia think 'grandparent(alex,X)'
```

Facts use lowercase predicates/constants; uppercase names are variables in
rules and queries. Each result includes the supporting fact and rule chain. The
engine uses bounded forward chaining and reports a limit separately from an
unknown. No proof means unknown within the stored rule base, not false. It does
not understand arbitrary natural-language rules, negation, probabilities, or
unstored world knowledge. This symbolic engine is one component in a planned
CPU-first combination of retrieval, exact tools, local language models, and
inspectable reasoning; it is not GPT-level capability by itself.


### Source episodes and resilience audit (experimental)

Each fact or rule is tied to a source episode. If you add evidence without
`--episode`, ELIA creates a new episode for that record and prints its ID. To
group several records from the same original evidence, create an episode first
and reuse its ID:

```sh
./bin/elia reason add-source 'owner-provided system notes'
./bin/elia reason add-fact 'supports(linux)' --source 'line 1' --episode SOURCE_UUID
./bin/elia reason add-rule 'supports(X) -> compatible(X)' --source 'owner rule' --episode SOURCE_UUID
./bin/elia reason sources
./bin/elia reason resilience 'compatible(linux)' --max-sources 32 --max-evaluations 128 --max-combination-size 2
```

The audit temporarily withholds one episode or a pair and reruns the query
without changing the stored facts or rules. It reports minimal source groups
whose removal makes a previously supported binding unprovable, surviving
proofs, evaluation counts, and coverage. Default search budget is 128; up to
528 evaluations can cover every single and pair among 32 episodes. Larger
source inventories or exhausted budgets are reported as incomplete. Legacy
facts and rules are migrated atomically and receive separate episode IDs;
matching old labels are not assumed to mean the same original source.

A result of unknown means the remaining rule base cannot prove the query; it
does not mean the answer is false. The audit measures robustness to selected
omissions, not evidence truth, causal impact, or general intelligence. It is
an engineering experiment based on established provenance and Datalog ideas,
not a claim of scientific novelty.


## Proof-to-evidence investigation

`./bin/elia reason investigate QUERY` joins the bounded proof-gap report to
ELIA's local lexical memory. For each of up to eight distinct missing ground
facts, it searches by the fact's argument terms and returns at most three
source-linked note leads, with note text capped at 1,200 characters. Each
lead includes its source event ID and note creation/update times. This is a
local search over the existing index; it does not call a model or change stored
facts, rules, or notes.

A lexical hit is only a lead. Similar words do not establish that a note
supports the candidate fact. Review the cited note and its source, then add a
fact explicitly only when the evidence warrants it. Dates help identify
potentially stale notes, but a timestamp or source link does not establish
truth. Search results are capped; missing facts outside the cap are not
searched, and conflicting or stale notes may not all be retrieved. The command
does not translate arbitrary natural language into predicates, resolve
conflicting notes, or assert that a query is true. Its contribution is an
ELIA-specific workflow
that connects symbolic proof debugging to evidence lookup while preserving
human confirmation, not a new general reasoning method.

Example:

    ./bin/elia reason investigate grandparent(alex,lee)


## Temporary what-if proofs

Use `reason what-if` to compare the current result with a bounded set of
explicit temporary facts:

    ./bin/elia reason what-if 'can_access(dana,system)' --assume 'role(dana,admin)'

ELIA reports the ordinary result and any new answers that follow under the
assumptions. Proof traces mark assumed premises with `type: hypothesis` and
`persistent: false`. Up to eight ground facts are allowed. The command never
saves assumptions to the facts table; use `reason investigate` first to find
source leads, inspect them yourself, and then decide whether to test a candidate
fact hypothetically. If the base search is incomplete or its answer list is
truncated, ELIA marks the comparison incomplete instead of claiming a proof is
new.

This is conditional rule reasoning, not fact validation. The positive Horn
engine has no negation or integrity constraints, so it cannot determine whether
an assumption contradicts another record or whether it is true. A conditional
proof means only that the stored rules derive the result if the assumptions are
granted. It does not establish those assumptions.


## Multi-AI source review

`reason review` accepts a JSON package from stdin with a frozen reviewer roster,
a source excerpt, a ground candidate fact, and each AI's structured verdict. It
selects a candidate only when every rostered reviewer returns `SUPPORTS` with an
exact quote contained in the excerpt and the roster spans at least three
provider families. A quoted contradiction returns `disputed`; missing reviewers
return `incomplete`; unclear, irrelevant, malformed, or ungrounded votes abstain.
A selected candidate is passed only to `what-if`; it is never added to SQLite.

The JSON package fields are `claim`, `query`, `source_id`, `excerpt`,
`reviewers` (`id` and `family`), and `responses` (`reviewer_id`, `verdict`,
`quote`, and `reason`). The caller must dispatch the same excerpt to each
reviewer and freeze the roster first. Example:

    ./bin/elia reason review <<'JSON'
    {"claim":"role(dana,admin)","query":"role(dana,admin)","source_id":"source-17","excerpt":"Dana is an administrator.","reviewers":[{"id":"claude","family":"anthropic"},{"id":"gemini","family":"google"},{"id":"copilot","family":"github-copilot"}],"responses":[{"reviewer_id":"claude","verdict":"SUPPORTS","quote":"Dana is an administrator.","reason":"Direct statement."},{"reviewer_id":"gemini","verdict":"SUPPORTS","quote":"Dana is an administrator.","reason":"Direct statement."},{"reviewer_id":"copilot","verdict":"SUPPORTS","quote":"Dana is an administrator.","reason":"Direct statement."}]}
    JSON

This command aggregates already-collected responses; ELIA is not automatically
paired with the browser tabs or Instance Manager. Only dispatch excerpts that
are safe to share with every reviewer; never include credentials or private
material without explicit authorization. A literal quote can still be out of
context or fail to entail the predicate. AI agreement only selects a tentative
candidate for hypothetical reasoning; it does not establish truth.


## Proof-gap diagnostics

The command ./bin/elia reason gaps QUERY performs a read-only, bounded
backward search when a ground query is unknown. It reports minimal sets of
missing base facts that would complete paths through the stored rules, together
with rule sources and any already-known fact evidence on each path.

Example:

    ./bin/elia reason gaps grandparent(alex,lee)

A proposed missing fact is only a hypothesis to check. The command does not
ask for or save an answer and does not modify the reasoning database. It only
treats a predicate as a possible missing base fact when that predicate appears
in a rule body and never appears as a rule head. Queries with variables are
rejected. Search is bounded by depth, expansion, and plan-count limits. Body-only rule
variables are tried against constants already present in the query, facts, and
rules; because that observed term set may be incomplete, those results are
labeled partial. If no supported base-fact path exists, ELIA
reports that a missing rule, vocabulary mismatch, or false query may explain
the result. This is a proof-debugging aid, not natural-language understanding,
and it does not establish that any proposed fact is true.


### Predicate/arity index profile (2026-10-15)

The rule evaluator now keeps an insertion-ordered index keyed by predicate and arity. Rule-body and final-query scans only consider facts with the required signature, while proof order and provenance references remain unchanged. On a generated Lightsail fixture containing 3,000 irrelevant unary facts, 40 decoy rules, and one later valid target rule, the pre-index source (`86ff261e...`) returned `incomplete` in 7/7 asks because the 100,000 match-attempt budget was exhausted (median 44.452 ms; nearest-rank p95 47.208 ms). The indexed source (`b9ec12ac...`) returned a provenance-checked proof in 15/15 asks with 2 match attempts (median 20.782 ms; nearest-rank p95 24.079 ms). These timings include SQLite reload and parsing, exclude fixture construction, and describe only this generated workload; they are not a general performance or intelligence claim.


### Selective rule-body joins (2026-10-15)

The evaluator now orders each rule body by indexed candidate count, with deterministic original-position tie breaks. It restores premise order in proof records, so conjunction evaluation can become cheaper without changing proof presentation. The fixed synthetic reasoning benchmark remains 15/15 after this change. A larger held-out comparison of candidate examinations and intermediate joins remains to be measured; no claim about general language reasoning is made.


The reasoning benchmark now contains sixteen fixed synthetic cases. The added selective-join case checks a broad/narrow/marker three-body rule, exact provenance for all premises, and unchanged persistent records after count-guided ordering. The recorded 2,022 match attempts are specific to that generated fixture and include two closure rounds.


### Selective-join profile (2026-10-15)

On a fresh temporary store with 1,000 `wide`, 10 `narrow`, and one `marker` fact plus one three-body rule, the preserved pre-ordering source took 22,020 match attempts (15-run median 24.586 ms; nearest-rank p95 27.218 ms). The selective-ordering source took 2,022 attempts (median 8.226 ms; p95 10.398 ms). Both returned one proved answer and one derived fact. Fixture creation was excluded and the source was restored after each phase. These are measurements of one synthetic workload, not general performance or language capability.


### Held-out join differential (2026-10-15)

The separate `benchmark/heldout_join.py` harness compares the preserved pre-ordering evaluator with the current evaluator across 30 deterministic pure-Horn stores and three queries each. The latest 90/90 comparisons matched statuses, canonical answer/proof shapes, derived counts, completeness, and unchanged store counts. Candidate attempts improved in all 90 comparisons, with total attempts 276,798 to 273,036 and median 3,111 to 3,075. This check uses synthetic data and does not measure language understanding.


### Synthetic scaling and safety boundary (2026-10-15)

The bounded scaling profile uses fresh child processes at 500, 1,000, 2,500, and 5,000 facts. Peak RSS stayed below 28 MB. Query medians were 3.711 ms, 6.977 ms, and 17.909 ms at the first three scales, with complete proofs; the 5,000-fact run correctly returned `incomplete` because deriving one more fact would exceed MAX_FACTS. This documents a safety boundary, not a general scaling law.


### Deterministic capped answers (2026-10-15)

`ask()` now sorts bounded answer candidates by canonical conclusion before applying `max_answers`, keeping an answer and its proof together. The fixed reasoning benchmark has 17 cases; the new cap case returns the canonical first two answers from facts inserted in a different order and validates both fact and rule provenance.


### Read-only query-plan diagnostics (2026-10-15)

`elia reason ask QUERY --diagnostics` now exposes the selected indexed body order, estimated candidates per step, and actual candidate attempts. Diagnostics are disabled by default and do not change answers, proof provenance, capped ordering, or persistent records. The output contains predicate/rule metadata rather than fact contents beyond the existing query result.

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

Added `elia/outcome_policy.py`, a bounded CPU-only Beta-binomial table that
ranks already-valid strategies by task context. It accepts only independently
validated, deduplicated outcomes, caps entries and decision memory, exposes
sample counts and estimates, and falls back to the declared baseline when
 evidence is sparse. It stores no prompts or private content and cannot change
facts, rules, proof validity, provenance, or uncertainty. `benchmark/outcome_policy.py`
passes 6/6 checks.


### Bounded dead-end reuse

The planner can receive an in-memory `NogoodTable` through the cognitive loop.
It records exact dead-end states keyed by the complete planning problem and
reuses them only for the same state and signature. Entries are capped and expire
after bounded cycles. This is a performance optimization, not a new fact source;
planning semantics and persistent stores are unchanged.


### Structural planning skeleton reuse

Planning dead-end hints now use a symmetry-safe canonical form. Ground constants
are consistently renamed inside the complete initial state, goals, actions, and
rules signature. Isomorphic problems can reuse an exact dead-end state, while
different predicates, action structures, or rule sets cannot collide. This is
strictly an in-memory scheduling optimization and does not create facts or skip
validation of found plans.


### Shared subgoal certificates

`CognitiveLoop` now uses a bounded `SubgoalGraph` to reuse complete results
across query, diagnosis, what-if, and planning cycles. Keys include the full
request and current store context. Incomplete, truncated, and limit-reached
results are never cached. Reuse is an execution optimization and never writes
inferred facts.


### Deterministic cognitive batches

`CognitiveLoop.process_batch` accepts a bounded dependency DAG of existing cycle
requests. It validates cycles and unknown dependencies, schedules ready nodes
deterministically, and passes completed results to later nodes. Each node still
uses the normal context-bound subgoal certificates and specialist limits.


### Shared lattice certificate composition

A dependency batch now merges identical request payloads within one lattice. The
first node is resolved normally; later identical nodes receive a deep-copied
result marked `lattice_route=shared_certificate`. This is exact-payload sharing
with deterministic accounting, not speculative proof reuse.


### Anti-certificates in dependency batches

Required-success dependencies emit explicit bounded anti-certificates when a
predecessor is unknown, incomplete, or blocked. These certificates propagate
through required-success edges and prevent wasted downstream work. They are
transient scheduler metadata only and never become facts or rules.


### Verified conditional policies

The cognitive loop now supports a bounded `policy` route for finite observation
outcomes. It synthesizes an action tree only when every modeled branch reaches
the goal while preserving declared invariants. Budget exhaustion and failed
branches remain explicit non-success statuses; no action is executed and no
facts are written. `benchmark/policy.py` passes 5/5.

### Counterfactual intervention optimization

The cognitive loop now supports an `intervene` route over an explicit, bounded
set of hypothetical fact additions. It exhaustively ranks candidate subsets by
cost and proof-checked goal improvement, returning `optimal_within_budget`,
`no_feasible_intervention`, or `bounded_exhausted`. Interventions are isolated
overlays and never mutate persistent reasoning. `benchmark/intervention.py`
passes 6/6.

### Critical support sensitivity

The connected-AI brainstorm produced a proof-support sensitivity route. ELIA can
now mask each bounded source episode used by a complete proof and re-evaluate
the query in an isolated view. It classifies support as `critical`, `redundant`,
`conditional`, or `unknown`; incomplete or truncated masking never receives a
definitive label. The route is read-only and bounded by candidate and answer
caps. `benchmark/support_sensitivity.py` passes 6/6.

### Delete-relaxed goal analysis

The planner now computes a conservative ground-fact reachability closure while
ignoring deletes. If a requested fact is absent even from that over-approximation,
it returns `no_plan` before state expansion with `relaxed_goal_fact_unreachable`.
Because deletes are ignored, every real plan remains inside the approximation;
this check can only prove impossibility. `benchmark/planning.py` passes 11/11.

### Preparsed rule execution

Planning now parses the bounded Horn rule set once per request and reuses the
parsed form across state closures. The closure algorithm, rule order, proof
semantics, and limits remain unchanged; repeated parsing is removed from the
state-expansion loop.

### Static predicate reachability

Before search, the planner computes a conservative fixed point of predicates
reachable from initial facts through actions and Horn rules. If a requested goal
predicate is absent from that over-approximation, the planner returns a bounded
`no_plan` result without expanding states and records the reason in diagnostics.
Reachable goals use the normal planner, and cached nogood accounting remains
intact. `benchmark/planning.py` passes 11/11.

### Causal action indexing

The planner now indexes actions by the predicates in their preconditions and
considers only indexed candidates supported by the current closure, plus
unconditional actions. Full precondition checks and deterministic goal-gradient
ordering still run afterward. This reduces scans without changing applicability,
completeness bounds, or plan validation. `benchmark/planning.py` passes 10/10.

### Goal-gradient frontier ordering

Applicable planning actions are now ranked by deterministic goal progress,
causal-frontier progress, regression penalty, and stable action identity. This
changes only queue order, so bounded completeness and plan validation remain
unchanged while branchy searches can reach a direct goal earlier.
`benchmark/planning.py` passes 9/9 including a distractor-branch case.

### Causal retraction shadows

The bounded planner now maintains provenance-linked shadow keys for genuine
no-applicable-action dead ends. A shadow projects only predicates that can reach
the requested goals through action and rule dependencies. It can skip another
branch only when that projected state matches exactly; depth-limit and
incomplete results never create shadows. Shadows are in-memory, LRU/TTL bounded,
and advisory: they cannot assert facts, create proofs, or suppress a found plan.
`benchmark/nogood.py` passes 7/7 including a two-branch irrelevant-fact case.

### Topological explosion diagnostics

Cognitive batches expose bounded topology metrics for their dependency lattice:
connected components, edge density, cycle excess, and an explosion-risk flag.
These diagnostics are read-only and do not alter logical execution until a
future benchmark supports a separator policy.


### Policy validity envelopes (2026-10-15)

ELIA now exposes a bounded `envelope` cognitive route. Given explicit optional assumption atoms, it evaluates each modeled assumption world with the existing verified conditional-policy synthesizer and reduces successful worlds to subset-minimal proof supports. The result is `PolicyEnvelope.v1`: `complete` means all worlds were checked, while `partial`, `bounded_exhausted`, and `no_valid_world` remain explicit. Supports are sufficient within the checked model; omitted worlds are never treated as unsafe. `distance()` reports the conservative number of missing support atoms for a current world. The implementation is isolated in `elia/validity_envelope.py` and has no persistence or execution side effects.


### Verified policy composition (2026-10-15)

ELIA now exposes a bounded `compose` cognitive route. It independently verifies each supplied policy, checks declared handoff facts and action effect interference, and returns `compatible`, `conflict`, or `unverified_component`. A compatible result contains only verified components and explicit handoff evidence; conflicts are fail-closed and include the missing facts or interfering actions. The analysis is read-only and does not execute or mutate policies.


### Proof-carrying handoff contracts (2026-10-15)

ELIA now exposes a bounded `handoff` cognitive route. It compares upstream guaranteed facts with downstream required facts and forbidden facts, returning a read-only `HandoffContract.v1` result: `verified`, `refuted`, or `unknown`. Missing evidence is reported explicitly and never treated as proof. This makes policy transfer obligations inspectable alongside PolicyComposition.v1.


### Observation-conditioned belief reconciliation (2026-10-15)

ELIA now exposes a bounded `reconcile` cognitive route. It filters explicit candidate states using positive and negative observations, then re-verifies every surviving state against supplied policies. Results are `reconciled` when one policy covers all survivors, `guarded_handoff` when coverage is split across verified policies, `ambiguous` when coverage is incomplete, and `unreconcilable` when no state remains. Observations constrain the belief set and never mutate facts or policy state.


### Three-valued envelope observation analysis (2026-10-15)

ELIA now exposes an `observe` cognitive route. It evaluates PolicyEnvelope supports against positive and negative observations using explicit `in`, `out`, and `undecided` verdicts. `out` is permitted only for complete envelopes; incomplete or unknown evidence remains undecided. The route also ranks unobserved support atoms as deterministic probe candidates and never executes probes or mutates state.


### Bounded observation strategy (2026-10-15)

ELIA now exposes a `probe` cognitive route. It ranks unknown support atoms by worst-case live-support reduction and declared observation cost, returning a deterministic advisory sequence with explicit node and depth bounds. The route recommends observations only; it does not execute probes, alter beliefs, or treat a heuristic ranking as a proof of optimality beyond its budget.


### Proof-carrying avatar intents (2026-10-15)

ELIA now exposes an `avatar` cognitive route that compiles reasoning outcomes into `AvatarIntent.v1` envelopes for a future 3D client. A certified intent may animate only when its preconditions and transition are known and allowed. Unknown preconditions produce `request_observation`; uncertain or refuted reasoning, and disallowed transitions, produce `safe_stop`. The route never executes movement, animation, voice, or external I/O.


### Online avatar boundary (2026-10-15)

The Lightsail server now runs `elia-web.service` on `127.0.0.1:8787` and Nginx on public port 80 for `elia.c3cloud.org`. `GET /` is a minimal public status page; `GET /health` reports service status; `POST /v1/avatar/intent` requires a bearer token stored owner-only in `/srv/elia_ai/data/elia-web.env`. The service exposes no memory database, private notes, provider credentials, or filesystem API. HTTPS is intentionally not enabled until the owner points DNS at `3.15.29.65`; then a certificate can be added and HTTP redirected to HTTPS.

## ELIA research program

The research record for hierarchical expert materialization is indexed at
[research/README.md](research/README.md). It contains the proposal, hypotheses,
experimental design, lab notebook, negative-results register, technical designs,
benchmark reports, milestones, preprint draft, and artifact manifest. Research
claims must remain tied to recorded experiments and reproducible artifacts.
