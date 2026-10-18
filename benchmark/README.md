# ELIA — Expert-Layered Inference Architecture synthetic baseline benchmark

Run from `/srv/elia_ai/app` with `python3 -m benchmark.run`.

Memory cases use fresh temporary SQLite stores that are removed on exit. The
runner does not read or write the user's configured ELIA data directory. No
model, network service, third-party package, or private memory is used.

Every JSONL row includes `schema_version: 1`, a unique `id`, and a `kind`.
Kind-specific fields are:

- `retrieval`: `notes` (each with a `key` and `text`), `query`,
  `expected_keys`, and optional top-k `k` (default 5).
- `correction`: `original`, `corrected`, `before_query`, and
  `after_query`.
- `forget`: synthetic `note` and its `query`.
- `math`: `problem` and the exact `expected_text` answer marker.
- `math_reject`: unsupported `problem` and optional
  `expected_error_contains` parser-error marker.

The report contains case IDs and scores, not note text. Retrieval measures
existing FTS5 matching, not semantic retrieval. Math checks exact answer
markers and listed unsupported examples only.

Results apply only to this fixed synthetic set and deterministic prototype.
They do not establish broad language understanding, multi-turn reasoning,
model quality, or GPT parity. Keep held-out cases separate for future
comparisons.

## Symbolic reasoning benchmark

Run from the project root with
`PYTHONDONTWRITEBYTECODE=1 python3 -m benchmark.reasoning`. The runner and
cases are separate from the memory/math baseline above. Each case uses a new
temporary private SQLite store that is removed on exit; it never reads the
configured ELIA database or calls a model,
network service, or third-party package.

The fifteen fixed cases cover a multi-step ancestry chain with proof-tree validation
against stored facts and rules, variable query bindings, `unknown` versus
`false`, a complete one-source audit, evaluation-budget exhaustion, and a
12-route case that exceeds the audit's 10-alternative-proof display cap. The
report includes per-case checks and separates query status from audit coverage.

For this audit, `complete` means the requested candidate single/pair omission
checks and returned proof reporting were complete within configured bounds. It
does not prove that every possible proof tree in the rule base was enumerated.
`incomplete` explicitly covers exhausted budgets or truncated proof output.
`unknown` means no proof was found in this finite rule base; it does not mean
false. The 12-route case verifies the expected distinction: all 78 candidate
omission checks complete, but the overall report remains incomplete because
additional alternate proof scenarios exceed the display cap. Two more
cases verify that a temporary ground assumption can close a multi-step proof,
that an irrelevant assumption leaves the query unknown, that hypothetical
proof nodes are marked nonpersistent, and that the stored facts/rules/source
counts do not change. Six more cases exercise multi-AI evidence review: a
unanimous candidate can close a conditional proof, while a quoted contradiction,
missing reviewer, fabricated quote, unclear vote, or insufficient provider
families prevents selection. These cases also verify that the persistent store
remains unchanged.

The indexed-reasoner case generates 3,000 irrelevant predicate facts and 40
decoy rules before a valid target rule. It checks that predicate/arity filtering
still returns a complete, provenance-validated proof within the existing
unification budget and leaves persistent records unchanged.

This is a fifteen-case synthetic baseline, not a held-out test set. It does not
measure arbitrary language understanding, real-world truth, model quality, or
GPT-level capability. The separate latency profile in `HANDOFF.md` is specific
to its exact generated workload and the Lightsail host.


### Predicate/arity index profile

The indexed-reasoner case is a correctness and resource-bound regression. Before the index, the generated 3,000-fact/40-decoy fixture exhausted the 100,000 match-attempt budget before reaching its valid target. After the index, the same fixture produced a complete proof with 2 match attempts. A separate repeated profile on Lightsail measured 7 pre-index asks at median 44.452 ms (nearest-rank p95 47.208 ms), all incomplete, versus 15 post-index asks at median 20.782 ms (nearest-rank p95 24.079 ms), all proved. The p95 is the nearest ranked sample because each sample is small; fixture construction is excluded. These figures are workload-specific and do not measure language quality.


The sixteenth case, `selective_join_reduces_candidates`, generates 1,000 broad facts, 10 narrower facts, and one marker fact for a three-body rule. It verifies one exact answer, all three premise proofs, unchanged persistent counts, and the deterministic indexed run's 2,022 match attempts across its two evaluation rounds. This is a regression fixture for join ordering, not a baseline-vs-optimized timing claim.


### Held-out differential join check

`PYTHONDONTWRITEBYTECODE=1 python3 benchmark/heldout_join.py` loads the preserved pre-ordering source and current source, generates 30 deterministic pure-Horn stores, and compares three queries per store (90 comparisons). It canonicalizes answer order, compares proof shapes, statuses, derived counts, completeness, and store counts, and records candidate attempts. The latest run had 0 mismatches, unchanged stores in all cases, and fewer attempts in 67/90 comparisons; total attempts fell from 351,115 to 347,662 (median 3,900 to 3,837). The harness uses 30 constants and a 50-answer cap so the differential result is not confounded by truncation. It is held-out synthetic evidence, not a natural-language evaluation.


### Bounded scaling profile

`PYTHONDONTWRITEBYTECODE=1 python3 benchmark/scaling_profile.py` runs three fresh child processes at 500, 1,000, 2,500, and 5,000 synthetic facts. It records build time, query latency, match attempts, status, and peak RSS. The latest run stayed below 28 MB peak RSS: query median was 3.711 ms at 500 facts, 6.977 ms at 1,000, and 17.909 ms at 2,500, all `proved` with two match attempts. At 5,000 facts the result was consistently `incomplete` because the derived fact would cross ELIA's MAX_FACTS safety cap; peak RSS was 27,720 KB. These are host- and fixture-specific measurements.


### Canonical answer-cap ordering

The seventeenth fixed case, `canonical_answer_cap_order`, checks that `ask()` collects bounded candidates, sorts conclusions canonically, and applies `max_answers` afterward. With facts inserted as `p(c)`, `p(a)`, `p(b)` and a cap of two, it returns `q(a)` and `q(b)` with valid proofs and reports the existing truncation flag. This prevents selective join order from choosing a different capped subset. Collection remains bounded by the configured fact and match limits.


### Diagnostics check

The reasoner API and CLI expose optional read-only diagnostics. A synthetic integration case verifies that a one-fact relation is planned before a 20-fact relation, reported estimates and actual attempts are bounded and accurate for that case, diagnostics are omitted by default, and proof output is unchanged.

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

### Outcome policy benchmark

`PYTHONPATH=. python3 benchmark/outcome_policy.py` passes 6/6 checks for sparse
baseline fallback, validator gating, successful strategy selection, duplicate
rejection, bounded evidence, and context isolation.
