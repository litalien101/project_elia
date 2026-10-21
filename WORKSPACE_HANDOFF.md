# Keep the companion ELIA handoff current

**ELIA means Expert-Layered Inference Architecture.**

This file is a required companion to `AGENTS.md`. Read it whenever starting or
resuming ELIA work coordinated from the companion `/srv` workspace.

## Required synchronization

The owner maintains a current handoff at `/srv/ELIA_AGENT.md` on the companion
development workspace. Whenever ELIA work changes a material fact recorded
there (project location/access route, service or UI state, capabilities,
architecture or safety limits, decisions, task status, or next actions), the
responsible AI must update that companion file before marking the ELIA task
complete. Update its verification date and distinguish directly observed facts
from assumptions. Do not copy credentials, tokens, private memories, or
conversation content into either handoff.

The Lightsail server and companion workspace are separate systems. The path
`/srv/ELIA_AGENT.md` means the companion workspace file, not a file to create on
this server. Use an explicitly available, authorized route to edit the
companion copy; do not assume this server can write to it. If that route is not
available, do not claim synchronization is complete: record the exact changes
needed in the task handoff and tell the owner that the companion file still
needs updating.

At task start and resume, read the companion handoff if the coordinated work
surface provides it, then verify current facts against source, runtime, and the
shared ledger. The handoff is a snapshot, never proof of current state. Before
finishing, compare the companion handoff's ELIA task list and next actions with
the ledger and update stale entries. Keep older dated details only when they
remain useful and label them as historical.

## Scope and safety

- Keep ELIA source and build work under `/srv/elia_ai/app` on this Lightsail
  host. Do not recreate a local ELIA checkout in the companion workspace.
- Follow this project's `AGENTS.md`, `README.md`, `ARCHITECTURE.md`,
  `ROADMAP.md`, `DECISIONS.md`, and `docs/CONTRIBUTING.md` before changes.
- Coordinate companion-workspace tasks in its `workspace_coord.py` ledger,
  with exact paths and checkpoints. Ledger claims are cooperative, not locks.
- Never put private runtime data, credentials, tokens, personal memories, or
  conversations in either handoff. Do not claim a check, deployment, or remote
  action unless it was actually performed and observed.
- Preserve the project's rule not to add or run tests unless the owner asks.

## Owner-directed efficient-model exploration (2026-10-16 21:28 UTC)

The owner redirected the immediate work to explore an efficient local language-model design for this fixed Lightsail host. Companion ledger task elia-capability-roadmap-brainstorm-20261016 is active. Across three dispatch rounds to 15 configured responders (45 requests total), 10 requests are complete and 35 are still queued; in the newest round, 3 of 15 replied and 12 remain pending as of 21:40 UTC. Two completed messages echoed the question instead of giving recommendations, leaving eight substantive replies. This is not an all-responder consensus.

Synthesis of the eight substantive replies: the useful recurring direction is a modular pipeline that routes exact math, memory retrieval, and rule proofs to ELIA’s deterministic components and reserves a local language model for flexible language tasks. Replies disagree on model family and whether speech should run on the browser or VPS. Several propose recurrent/state-space models (such as RWKV or Mamba) and browser/WASM speech; these are hypotheses here, not measured wins. Some replies assumed much less RAM than the host inventory found, and none establishes GPT parity.


The one-core CLI feasibility run above is historical. A matched, two-vCPU, loopback warm-API comparison was completed on 2026-10-16 with synthetic prompts; measurements and limits are recorded below. Both models and llama.cpp were temporary and were not installed into ELIA.

Next: continue collecting pending replies and freeze a synthetic scorecard for source grounding, rule following, summary faithfulness, latency, and memory. Compare the deterministic baseline and local model candidates on identical cases before adding speech or deploying a model. Treat design ideas as hypotheses until measured; do not claim GPT-level ability or a new architecture from these small checks.

## Temporary local-model comparison (2026-10-16 21:37 UTC)

Owner-authorized synthetic benchmark on the Lightsail CPU host. llama.cpp b11687 (commit c804754529cf51f86e66847f093e7cf639c7b4d3) served one model at a time on 127.0.0.1:19876; each process used two threads, CPUs 0-1, context 1024, one slot, and low generation priority. The existing elia-web.service stayed active and unchanged. Each run had one warm-up request followed by three identical prompts: a source-citation explanation, a proposal-versus-completed rule question, and a two-bullet event summary. Temperature was zero, output cap 100 tokens, and model thinking was disabled to test user-facing answers. This is a three-prompt diagnostic, not a general reasoning benchmark.

| Model | Mean warm API latency | Range | Peak RSS | Observed prompt behavior |
| --- | ---: | ---: | ---: | --- |
| Qwen3.5-0.8B Q4_0 | 3.30 s | 2.93-3.86 s | 1.13 GB | Explained citations; reached the correct “No” but gave an irrelevant reason; returned three bullets despite the requested two. |
| Qwen3-1.7B Q4_K_M | 5.68 s | 4.23-8.37 s | 2.12 GB | Explained the rule correctly and returned two bullets; changed a Tuesday instruction to inspect into a claim that inspection happened, so the summary was not fully faithful. |

The larger model was about 1.7x slower by mean latency and used about 1.9x peak memory on this short run, while it followed the rule and bullet-count constraints better. Both models made a factuality/faithfulness error in the summary. The comparison also changes model family and quantization (Qwen3.5/Q4_0 versus Qwen3/Q4_K_M), so it does not isolate parameter count or architecture. Server-side enable_thinking=false was needed; without it, both reached the 100-token cap in reasoning output and returned no usable answer.

Artifacts were fetched at pinned Hugging Face revisions and matched publisher-provided SHA-256 values: Qwen3.5-0.8B 57d1997790d1744fba5b40a7317df71ea5e2acee28c47e78f0cce39c0703f8cf; Qwen3-1.7B d2387ca2dbfee2ffabce7120d3770dadca0b293052bc2f0e138fdc940d9bc7b5; llama.cpp release archive 97f18b24b251bef2d0f28e0a767a7e08f07368d7b45df0009f41551fceaecfd1. The owner-only directory /srv/elia_ai/data/.elia-model-comparison-20261016 retains the synthetic results, runner, and pre-edit handoff backup; downloaded models, runtime binaries, and logs have been removed after measurement. No private memories, conversations, or active memory database were read.


The prior memory/math validation recommendation remains useful background, but is superseded for the immediate owner-directed milestone below.

## Earlier validation recommendation (2026-10-16)

The current recommendation is an owner-reviewed acceptance pass for existing memory and math behavior, followed by measured synthetic evaluation. The owner reviewed the ProofCheck explanation and replied “clear” on 2026-10-16. The card verifies a derivation only; it does not establish premise truth, safety enforcement, or action execution.

Five of 15 configured AI responders replied to the shared bounded brainstorm. All five favored validating existing user-facing flows and/or reviewing the proof explanation before expansion. Ten replies remained pending at the last sequential poll, so this is a five-response consensus, not a completed all-responder vote.

Suggested sequence: (1) the owner has confirmed the graph proof-card explanation is clear; (2) with owner-approved synthetic data, walk through saving a note, checking its source, correcting it, and deleting it, recording whether provenance remains clear and deleted content disappears from ordinary retrieval; (3) any broader held-out evaluation needs an owner-approved frozen task set and scoring rules. Do not read private memories or execute external actions. The contributor guide requires owner authorization before additional tests or benchmarks.

Owner input needed: approve any separate held-out synthetic benchmark cases and scoring rules if a broader evaluation is wanted. Defer decision runtime, adapters, voice, humanoid rendering, and hardware-dependent model work. Keep face assets unused until cognitive regions have real contracts and live projections, per the roadmap.

See the companion `/srv/ELIA_AGENT.md` and ledger task `elia-next-milestone-all-ai-20261016` for the handoff and current response counts. Recheck the ledger and live state before acting.

## Completed synthetic walkthrough (2026-10-16)

A bounded CLI walkthrough used an AI-generated synthetic note in the new owner-only disposable store `/srv/elia_ai/data/.elia-milestone-synthetic-20261016`. Save and source display succeeded; correction retained/displayed the prior source and corrected text; ordinary search found the corrected text and not superseded text; deleting the note removed it from ordinary search. The disposable store was then removed. The separate deterministic math command `solve '3/4 + 25%'` returned exact answer `1`.

The active memory database was not opened. This is one narrow CLI walkthrough, not owner sign-off on the memory interface. The owner later confirmed the ProofCheck explanation was clear; approval of any broader synthetic cases remains outstanding. Do not claim the synthetic walkthrough means the owner approved its content or scoring expectations.

## Fixed synthetic baseline result (2026-10-16)

The existing 30-case memory/math benchmark was run from `/srv/elia_ai/app` after hashing the runner and case file. Result: 29/30 passed (96.67%). Correction 4/4, deletion 2/2, math 8/8, and unsupported-math rejection 4/4 passed. Retrieval was 11/12; recall@k and mean reciprocal rank were both 0.9167.

The only miss was `retrieve-river`. Its query is “river sensor battery replacement”; its expected note says the battery should be “replaced.” Before the fix, FTS query construction required every literal token to match under the `unicode61` tokenizer, so “replacement” did not match “replaced.” This is a fixed synthetic baseline, not held-out evaluation or a broad language-understanding measure. The runner used disposable SQLite stores; no temporary benchmark directories remained, and the active ELIA memory DB was not opened. No code or case data changed.

This baseline miss motivated the lexical morphology update below. The benchmark cases remain unchanged as the before result.

## Lexical search morphology update (2026-10-16)

`elia/store.py` now configures FTS5 with its Porter English stemmer. A version-2 migration transactionally rebuilds only the derived `memory_fts` index from current memory text and tags, in batches of 128. It leaves memory, source-event, and revision rows untouched. A synthetic old-schema database migrated from `unicode61` to `porter unicode61`; the search then matched the `replacement`/`replaced` example and preserved the synthetic source note.

The existing fixed baseline was rerun without changing its cases: 30/30 passed (100%). Retrieval 12/12, correction 4/4, deletion 2/2, math 8/8, unsupported-math rejection 4/4; retrieval recall@k and mean reciprocal rank were both 1.0. Each case used a temporary store, and no temporary benchmark directory remained.

The active private memory database was not opened or migrated. Its derived index upgrades transactionally the next time a CLI/cognitive path opens it through `MemoryStore`. Porter stemming is English-specific; it is lexical morphology handling, not semantic retrieval or multilingual stemming. No held-out multilingual benchmark was run. A source backup is retained at `/srv/elia_ai/app/elia/store.py.pre-porter-20261016-2053.bak`.

## Read-only Lightsail hardware inventory (2026-10-16 21:16 UTC)

A read-only host inventory was collected over verified SSH for ELIA planning.
No stress/throughput benchmark was run and no private memory database or
credential file was accessed.

- OS/kernel: Amazon Linux 2023.12.20261013; Linux 6.1.188-233.393.amzn2023.x86_64; x86_64.
- CPU: 2 online vCPUs, one reported socket/core with two threads; Intel Xeon Platinum 8259CL at 2.50 GHz. AVX2, AVX-512, FMA, AES, and BMI CPU flags are present.
- RAM: 16,170,636 kB reported by /proc/meminfo (~15.4 GiB); free reported 14 GiB available during inventory. No swap was configured.
- Disk: root XFS filesystem on /dev/nvme0n1p1, 160 GB total, approximately 2.9 GB used and 158 GB available at inspection.
- Accelerator: nvidia-smi was unavailable and PCI inventory showed an Amazon virtual display device, not an NVIDIA GPU. Treat this as no NVIDIA/CUDA GPU detected by these checks.
- Runtime: elia-web.service was active as ec2-user, running /usr/bin/python3 /srv/elia_ai/app/web_service.py; service start was 2026-10-16 20:29:49 UTC. /usr/bin/python3 is Python 3.9.25. The service process reported about 12.6 MiB current memory at inspection.
- Load was near zero (0.00, 0.00, 0.00). The checked cgroup CPU set listed CPUs 0-1; no usable cpu.max or memory.max values surfaced in the inspected cgroup root, so this does not establish the absence of all container/service limits.
- llama-cli, llama-server, whisper-cli, and piper were not found on PATH. This PATH check is not a complete filesystem/model inventory and does not establish that no model files exist.

Planning inference: the observed 2-vCPU / roughly 16-GB / 160-GB shape is consistent with a Lightsail memory-optimized 16-GB bundle, but the exact subscribed bundle was not queried or confirmed. AWS CPU burst balance/metrics were not available from this host inspection. Do not treat AVX-512 as evidence of GPU-class inference performance. Before selecting a local language or speech model, measure actual end-to-end latency and memory on a controlled synthetic prompt; this inventory alone gives no tokens-per-second result.

## Tiny local model CPU smoke check (2026-10-16 21:25 UTC)

At the owner's request, a bounded synthetic-input inference check ran on the
Lightsail host. This did not change ELIA source or the live service and did not
open private memory.

- Model: ggml-org/Qwen3.5-0.8B-GGUF, Qwen3.5-0.8B-Q4_0.gguf (563 MB), fetched at pinned repository revision 8fea620810c4afa23dd6443f999a48574c1611a3. File SHA-256 matched the publisher's 57d1997790d1744fba5b40a7317df71ea5e2acee28c47e78f0cce39c0703f8cf.
- Runtime: official llama.cpp CPU release b11687, commit c80475452; archive SHA-256 matched GitHub release metadata (97f18b24b251bef2d0f28e0a767a7e08f07368d7b45df0009f41551fceaecfd1).
- Load-limited settings: one pinned vCPU, low OS/thread priority, 512-token context, temperature 0, reasoning disabled, no warmup. Three synthetic prompts tested a source explanation, a two-premise rule, and a short summary.
- Prompt processing: 44.1, 50.4, and 49.4 tokens/s (mean 48.0). Generation: 11.0, 11.0, and 11.3 tokens/s (mean 11.1).
- Cold CLI wall time per answer: 4.39, 3.21, and 5.56 seconds; each includes loading a fresh model process. This is not the warm latency of a persistent server.
- Peak process RSS: 989,896-992,608 kB (about 0.95 GiB).
- Qualitative smoke check: the source explanation was sensible. The rule prompt got the yes/no conclusion but omitted its requested reason. The summary used two bullets but left out the Tuesday wheel inspection.

ELIA's web service remained active after the run. The result shows that a sub-1B quantized model can run within the RAM budget and produce about 11 tokens/s on one vCPU. Three prompts cannot establish broad reasoning quality; one-core output speed does not measure the best two-vCPU throughput, warm API latency, concurrent voice workload, or end-to-end ELIA performance. This model is a feasibility sample, not a selected ELIA dependency. The model and runtime were staged only in /srv/elia_ai/data/.elia-model-benchmark-20261016; the temporary directory was removed after recording the result.

## Completion checklist

1. Verify material status against live source/runtime and current ledger.
2. Update `/srv/ELIA_AGENT.md` on the companion workspace when ELIA facts or
   open work changed.
3. Record what was synchronized and the evidence in the shared task checkpoint.
4. If companion access was unavailable, list the exact unsynchronized facts and
   leave the handoff explicitly pending instead of reporting completion.

## Synchronized status update (2026-10-17 00:19 UTC)

The serious synthetic local-model comparison is complete and preserved in
`/srv/elia_ai/data/.elia-model-comparison-20261016-serious-v2`. Five temporary
quantized CPU candidates were compared with the same 30 synthetic prompts:
Qwen3.5-0.8B 61.7% at 3.96 seconds mean latency and 1.63 GiB peak RSS;
Qwen3-1.7B 90.0% at 5.61 seconds and 2.31 GiB; Qwen3-4B 88.3% at 12.72
seconds and 4.55 GiB; Qwen3.5-4B 91.7% at 20.92 seconds and 6.11 GiB; and
Phi-4-mini 86.7% at 10.48 seconds and 3.95 GiB. These are synthetic
measurements, not GPT-parity evidence. No production model was installed and
no private memory or conversations were read.

## RoutingMap.v1 and CognitiveLoop update (2026-10-17)

Remote ELIA now contains an optional `RoutingMap.v1` in
`elia/routing_map.py`. It learns verified task-to-route outcomes with bounded
exploration, ignores unverified feedback, and does not mutate model weights.
The initial synthetic comparison scored adaptive routing 20/25 (80%) versus
fixed routing 5/25 (20%). A separate frozen held-out set scored adaptive
routing 12/12 (100%) versus fixed routing 4/12 (33.3%); the map was not
updated during held-out evaluation.

`elia/cognitive_loop.py` can receive the optional map and select between its
existing cached-proof query path and direct inference. The default no-map path
is unchanged. Existing cognitive-loop checks passed 12/12 and new integration
checks passed 3/3. The live web service was not restarted.

The next engineering gate is a larger held-out task distribution and measured
model/module routing. Native sparse expert loading remains unimplemented and
must be evaluated separately from this task-level routing result.


## Extended RoutingMap evaluation (2026-10-17 00:21 UTC)

A larger frozen 60-case synthetic task-family evaluation was run after fitting
RoutingMap.v1 only on the original 25 training cases. The map was not updated
during evaluation. Adaptive routing selected the preferred route in 48/60 cases
(80.0%), while fixed first-candidate routing succeeded in 16/60 (26.7%).

Known task families scored 40/40 (100.0%) adaptively versus 8/40 (20.0%)
fixed. Unseen families scored 8/20 (40.0%) adaptively and 8/20 (40.0%) fixed.
This shows that the current map learns exact task-family routing well but does
not yet infer the meaning of new task families. The result is synthetic
routing evidence, not a language-model quality claim.

The next design gate is semantic task features or a small request classifier
that can map new requests to known route families, followed by another frozen
evaluation. Native sparse expert loading remains a separate future experiment.


## TaskFeatureRouter.v1 update (2026-10-17 00:24 UTC)

Added the optional deterministic `TaskFeatureRouter.v1` feature layer at
`elia/task_router.py`. It maps bounded request text to stable task-family IDs
using transparent token features before RoutingMap selection. It is not a
language model and does not change model weights or private data.

On 30 frozen synthetic requests, family classification and route selection both
scored 27/30 (90%). Known families scored 19/20 (95%); unseen families scored
8/10 (80%). The RoutingMap was not updated during evaluation. This improves
the earlier unseen-family routing result, but the cases are synthetic and do
not establish broad natural-language understanding.

The feature router remains optional and is not yet wired into live
CognitiveLoop construction. The next gate is an integration benchmark using
request text, followed by a larger held-out set before any model-expert
loading work.



## TaskFeatureRouter CognitiveLoop integration (2026-10-17 00:27 UTC)

`elia/cognitive_loop.py` now accepts an optional `TaskFeatureRouter.v1`. For
query requests, supplied `text` (falling back to `query`) is classified into a
bounded task-family key before `RoutingMap.v1` chooses between the existing
`adaptive_query` and `direct_query` paths. Verified route feedback is recorded
under that same family key. The no-router and no-map behavior remains unchanged;
classifier metadata is additive only when the classifier is supplied.

The new `benchmark/task_router_cognitive_loop.py` passed 5/5 synthetic checks
for math, memory, safety, unknown-family fallback, and the plain-loop
compatibility path. The existing cognitive-loop suite passed 12/12 and the
routing-map integration suite passed 3/3. Remote hashes: `cognitive_loop.py`
`5c6cc5ca451db648292cb5ad3acb595c11e13669ae65fecf73c0646648c58c69`;
`task_router_cognitive_loop.py`
`fa6cd11245586bcd05d913d15f89c33e77ccd25e2d8c6be265bf821129dc74c5`.
The live web service was not restarted.


## TaskFeatureRouter held-out evaluation (2026-10-17 00:29 UTC)

A frozen 40-case synthetic held-out set evaluated the classifier after fitting
no features or map statistics on these cases. Family classification was 37/40
(92.5%): 11/12 for the three map-trained families (math, memory, safety) and
26/28 for the other families. The three misses were lexical-overlap cases:
one safety request was classified as conversation, and two debugging requests as
coding. The map was fit only for math, memory, and safety; all held-out cases
therefore used the adaptive fallback route. That gives fallback coverage, not
evidence that the map learned route preferences for unseen families. The map was
not updated during evaluation. Runner hash is
`7e13d2d35c3614599557b29885a2a1c569a170d3c9432c7c7062e2c0d1a0e1a3`; cases
hash is `7498ead1b79ad822c81545e80ecc29a7274554678b57f54ae49ca84fb6ca0837`.
Native sparse expert loading remains a separate experiment.


## Route-diverse RoutingMap evaluation (2026-10-17 00:32 UTC)

A frozen 40-case synthetic evaluation assigned five task families a verified
preference for `adaptive_query` and five a verified preference for
`direct_query`, then evaluated new request text without updating the map.
Task-family classification was 36/40 (90.0%); route selection was 38/40
(95.0%). The two route misses came from classifier errors (planning classified
as conversation, and research as grounded), so the result measures the map's
ability to follow distinct verified family preferences while also exposing the
classifier's lexical boundary. The map snapshot was unchanged during
held-out evaluation. Runner hash: `24dfeee436455951a0e43c48c996c112ec1e37a2f730cef0e2bc5b1637ab6e9c`; cases hash:
`4d12e3d9a49f0a86162743675574efa36872e9b228fcf5a7eb2799c700886f94`.
This remains synthetic routing evidence; it does not demonstrate model-quality
improvement or native sparse expert loading.


## Native sparse expert-loading feasibility gate (2026-10-17 00:36 UTC)

The current ELIA host has no installed model weights and no llama runtime in
its active project/data tree. The preserved serious comparison contains only
synthetic cases, result metadata, and hashes; its five evaluated candidates were
dense GGUF models. The current `RoutingMap.v1` and `TaskFeatureRouter.v1`
therefore demonstrate task/module selection only. They cannot make a dense model
load only the needed internal parameters.

The next real memory-saving experiment requires a natively modular model, such
as a mixture-of-experts or explicitly partitioned model, plus a loader/runtime
that can keep only selected modules resident. The experiment should compare
resident-memory, cold-load time, warm latency, and quality against a dense
baseline, using synthetic prompts and temporary owner-only artifacts. No model
was downloaded, installed, or connected to the live service during this gate.


## Native MoE CPU trial (2026-10-17 00:41 UTC)

A temporary owner-only trial used `Qwen1.5-MoE-A2.7B-Q2_K.gguf`, a native
`qwen2moe` model with 60 total experts and 4 experts used per token. The pinned
llama.cpp b11687 runtime loaded and executed it on the two-vCPU CPU host. With a
512-token context, two threads, 32-token output limit, and one synthetic prompt,
normal mmap used 11,048,992 kB peak RSS, 15.18 seconds wall time, and about 6.5
generated tokens/second. llama.cpp lazy mode used 11,049,108 kB peak RSS, 14.88
seconds wall time, and about 6.5 generated tokens/second. The near-identical
memory means this runtime's lazy tensor mode did not provide CPU expert paging
for this model; it is not yet the requested “only load the needed experts”
behavior. The temporary 5.89-GB model and runtime were removed after the trial.
Owner-only metadata remains at `/srv/elia_ai/data/.elia-moe-trial-20261017`.
This was synthetic feasibility evidence, not a quality or GPT-parity result;
the live service was not changed.


## ExpertResidencyCache.v1 simulator (2026-10-17 00:43 UTC)

Added a deterministic bounded LRU expert-residency simulator at
`elia/expert_cache.py` with a synthetic benchmark at
`benchmark/expert_cache.py`. It models expert loads, hits, and evictions without
loading model weights or performing inference. On a 40-request trace across four
task families, a capacity-2 cache kept at most two experts resident, achieved a
50% expert hit rate, and performed 38 evictions. A capacity-8 cache kept all
eight synthetic experts resident, achieved a 90% hit rate, and performed no
evictions. The benchmark passed 5/5 checks. This quantifies the memory/reload
tradeoff but is not yet connected to llama.cpp or real tensors. Source hashes:
`expert_cache.py` `0bd2491d859458d2e3d777fc092462d8c28e42f9f24771b7e73f74c17f854e5b`;
benchmark `564607d2ca7e0aaa961c1645ca1c93ea3b641d4e1741af6f746e2c54737de6a2`.


## Expert-cache locality evaluation (2026-10-17 00:45 UTC)

Extended the `ExpertResidencyCache.v1` synthetic benchmark to compare the same
40 requests interleaved across four task families versus grouped by family. With
a capacity-2 cache, interleaving produced a 50% expert hit rate and 38 evictions;
grouping produced a 90% hit rate and only 6 evictions. The full capacity-8
control also reached 90% with zero evictions. This shows why the learned task
router and the residency cache can reinforce one another: locality lets a small
cache retain useful experts longer. The result is a simulator measurement; no
real model tensors were loaded. Updated benchmark hash:
`f61dc5f88bebb8ab9c7c1c0cf00f12fdfa9f5e1d88828a75c3f190b42c8c3378`.


## LocalityScheduler.v1 (2026-10-17 00:46 UTC)

Added an optional bounded stable scheduler at `elia/locality_scheduler.py` and
`benchmark/locality_scheduler.py`. It groups independent request records by
`task_family`, preserves the first-seen family order, and preserves order within
each family. On the same 40-request trace and capacity-2 expert cache, the
scheduler raised the hit rate from 50% to 90% and reduced evictions from 38 to 6.
The benchmark passed 6/6 checks. This is an optional scheduling layer; it is not
wired into live request handling and does not load model tensors. Source hashes:
`locality_scheduler.py` `27211c1e75a999f134aea7ad6ddb33478db5463c240ba46581cbb96018fcc992`;
benchmark `2f712cb3eec03e579d6cfad68c835d55ea62504eccfec096b6260c23bb5a9142`.


## LocalityScheduler dependency guard (2026-10-17 00:47 UTC)

Hardened `LocalityScheduler.v1` so it rejects any request containing
`depends_on` instead of reordering dependency-bearing work. The locality
benchmark now passes 7/7, including this regression check; the capacity-2
interleaved/grouped results remain 50%/90% hit rate with 38/6 evictions. Updated
hashes: `locality_scheduler.py`
`3ab44f53a02533f7bdfa7b5a797aa44749be67e9e90b8cd20830ab9962a1d66e`;
benchmark `f9ceb65d00e5761cce0eb46ec426fa33cce87aec6cd87a27b3ceee54476a0e50`.


## Optional locality scheduling in CognitiveLoop batches (2026-10-17 00:49 UTC)

`CognitiveLoop` now accepts an optional `LocalityScheduler` and applies it only
when explicitly supplied to `process_batch`. Independent requests with bounded
`task_family` labels are grouped before execution; the default no-scheduler
batch order is unchanged. Dependency-bearing requests are rejected by the
scheduler rather than reordered. Existing cognitive-loop checks passed 12/12;
new `benchmark/locality_batch_integration.py` checks passed 4/4, covering grouped
execution, proof results, default ordering, and the dependency guard. Remote
hashes: `cognitive_loop.py`
`147404809b6a2586fc2b55bfad27dd06d0be77c253660de6fd5ba3f128d132a6`;
benchmark `94bccfff0e9f03b21d197bd4718d6cfb1b32180ff8aea5e1a3997e2b8edf0da3`.
The live service was not restarted.

## Real GGUF expert pager prototype (2026-10-17 02:25 UTC)

The pinned owner-only artifact `Qwen1.5-MoE-A2.7B-Q2_K.gguf` was inventoried
without running inference. Its GGUF metadata contains 24 transformer layers,
60 routed experts per layer, top-4 expert selection, and three expert tensors
per layer (`ffn_down_exps`, `ffn_gate_exps`, `ffn_up_exps`). The routed expert
bank is 5,060,689,920 bytes; one expert occupies 3,514,368 bytes per layer.

Added `elia/weight_pager.py` and `benchmark/weight_pager.py`. `ExpertPager.v1`
uses synchronous `pread` calls to load only selected expert byte ranges into a
fixed LRU slot pool per layer. It does not dequantize tensors or run model
inference; it is a real storage/residency prototype and does not claim an
inference backend integration.

On a 40-request synthetic trace traversing all 24 layers, capacity 2 per
layer held 168,689,664 bytes but thrashed at 0% hit rate because top-4 selection
exceeded the slot working set. Capacity 8 per layer held 674,758,656 bytes,
read 1,349,517,312 bytes, and reached 90% hit rate with grouped task-family
requests (192 evictions). Capacity 32 per layer held 1,349,517,312 bytes,
reached 90% hit rate, and had no evictions. These measurements show bounded
expert byte residency, not faster or correct language generation.

Source hashes: `elia/weight_pager.py`
`feb42e39b5c6bfd481b2ed123f92130cf37c686d39e97890a85165817a3b4b9b` and
`benchmark/weight_pager.py`
`4b5d2775d78c79b56555855e9fbe9d5e8880c7465fc671d04d44ca6c0ee227a9`.
The live service was not restarted or changed. The next gate is a runtime
adapter that remaps selected expert IDs into these compact slots and verifies
output equivalence against the full-residency baseline.


## Isolated CPU expert-paged inference proof (2026-10-17 20:30 UTC)

Codex took ownership of the superseded Antigravity and Copilot ELIA claims under
explicit owner authorization. The live elia-web.service and production source
were not changed. In the owner-only artifact
/srv/elia_ai/data/.elia-weight-residency-20261017, the isolated llama.cpp
scheduler now forces host slot-map copies, starts a split before each cache
lookup, orders forced-copy splits, and restores slot-map sources after the
scheduler rewrites graph inputs for a subsequent generation graph.

The clean bundled build completed with binary SHA-256
71b00061a01dff0ebde8190ff8e6e64b3015f7b1c71726f64331b5bc9f194ade.
Source hashes are ggml/src/ggml-backend.cpp
dd5d4bfe4cedd36d9f3f90e1a34f4f1a1ca8bf10fcd8f56642f58b927f9734b6 and
src/llama-moe-cache.cpp
963a607de2c3bf62daf00da3822e0e9cd8665aba0ec45113dd7971f78234c26a.
The artifact retains dated pre-edit backups for the scheduler and cache source.

A fresh bounded run using Qwen3-30B-A3B-Q2_K.gguf, a 627 MiB cache, one-token
generation, and no warmup exited 0 after 58.04 seconds, produced Paris, and
used 1,606,612 KiB peak RSS. Cache stats were 420 hits, 1,500 misses, 1,117
evictions, 2,580,480,000 source bytes advised, 4,500 madvise calls, and zero
failures. This is an isolated CPU proof of repeated graph execution and compact
expert residency; it is not deployed and does not establish model quality or
GPT parity. The next gate is an output-equivalence comparison against a
full-residency run, followed by review of whether the scheduler changes are
ready to promote into application source.


## ELIA mission and decision criteria (owner directive, 2026-10-17 20:59 UTC)

Every AI working on ELIA must preserve this objective: develop a novel, fast,
accurate inference system that makes a very large language model practical on
the real 16 GB Lightsail server. The goal is a new memory and execution design,
not a routine MoE wrapper or a benchmark-only imitation.

The current expert-residency pager is groundwork. Future work must optimize the
whole system together: model representation, expert selection, residency,
prefetch, eviction, routing locality, KV memory, batching, scheduling, and
quality control. Proposed ideas should be judged against a full-residency
reference using measured memory, latency, throughput, paging traffic, and
output quality.

A candidate is ready for promotion only when it fits the real memory budget,
produces acceptably equivalent output, has a measured speed and memory case, and
has a reversible integration path. Keep live ELIA production unchanged until
those gates are met. If progress reaches a design or implementation blocker,
use the connected AI tabs or messaging service for targeted ideas and record
the useful result in the coordination ledger and both handoffs.

## Hierarchical expert materialization direction and current correctness gate (2026-10-17 21:38 UTC)

The owner has selected a research direction beyond ordinary MoE paging:
**predictive expert materialization**. The system should decide how much of an
expert must exist at the moment of use, rather than only deciding which full
expert to page. The proposed resident path is a router, shared backbone, cheap
expert sketches, and a prediction/confidence engine. Cold storage retains full
experts. A staged representation can move from Level 0 identity/hash, through a
centroid or sketch and a compressed expert, to the full Q2_K expert. The sketch
handles high-confidence cases; low-confidence cases materialize more detail.

This is the central hypothesis to investigate after the execution path is
correct: hierarchical expert representations can preserve output quality while
reducing active memory and disk traffic by an order of magnitude, with latency
and quality measured together. Paging, quantization, delta experts, locality
batching, prefetch, eviction, and KV reduction are supporting mechanisms, not
the contribution by themselves.

The current isolated CPU cache is not yet a valid baseline for that research.
The source expert slices and uploaded cache-bank slices compare byte-for-byte,
and copied slot maps compare byte-for-byte. Nevertheless, a 4096 MiB cache
with zero evictions emitted `Paris` while full residency emitted `a`; repeated
runs produced `Paris` or `__`, and later-layer selected-expert order changed.
A temporary graph-reuse disable did not restore equivalence. This is a cache
compute/backend correctness blocker, not evidence that the pager is accurate.
The isolated source was restored to a compilable opt-in-MADV diagnostic state;
temporary trace and verification instrumentation was removed. The live ELIA
service and production source remain unchanged.

Next technical gate: compare cache-bank tensor metadata and `MUL_MAT_ID`
execution against full-residency tensors with a minimal single-layer or
backend-equivalence probe. Do not implement sketches or promote the pager
until a deterministic full-residency-equivalent reference exists. Every future
proposal must report memory, latency, throughput, paging traffic, and output
quality against that reference and retain a reversible integration path.

## Cache-bank probe update (2026-10-17 21:46 UTC)

A targeted metadata probe found that source routed experts are `CPU_Mapped`
buffers while cache banks are ordinary `CPU` buffers. Quantized type, tensor
shape, and strides match: gate/up are q2_K `[2048,768,128]` with
`nb=[84,672,516096]`; down is q3_K `[768,2048,128]` with
`nb=[110,330,675840]`. Cache banks correctly use a larger third dimension for
slots plus the guard slot. A full-residency `--load-mode none` control still
emitted `a`, so buffer type alone is not the explanation.

A slot-boundary probe confirmed every selected expert resolved to a slot in
`[0, n_slots)` and every upload fill was in bounds. The probe emitted no slot
or fill errors. Temporary metadata and bounds instrumentation was removed; the
isolated source was rebuilt cleanly. The correctness blocker therefore remains
inside the cache-bank/view execution path or scheduler/kernel interaction, not
simple byte copying, slot bounds, LRU eviction, or source-page discard.

Gemini was consulted through the connected AI service. Its useful hypotheses
were stale/off-by-one indirection and `MUL_MAT_ID` bank/view interpretation;
its zeroed-block heuristic was not adopted because it is not format-aware, and
its description of the non-mmap control was inaccurate. Next probe should
compare one controlled `MUL_MAT_ID` result using a source tensor and an
identically populated cache view before a full multi-layer generation.
## Routed expert-map race probe (2026-10-17 21:56 UTC)

The first-layer full-residency control selected source experts
`[84,53,1,119,68,16,110,5]` and emitted `a`. The earlier cache kernel trace
saw slot IDs `[5,3,3,7,4,2,6,2]` and different first-layer checksums, then
emitted `Paris`; those slot IDs do not match the callback's verified map for the
same source route. A temporary callback probe read the source route and map as
`ids=[84,53,1,119,68,16,110,5]` and `slots=[5,3,0,7,4,2,6,1]`. That run
emitted `a`, including with the CPU tiled path enabled in a separate run.

This narrows the blocker to an intermittent map handoff, graph reuse, or
backend execution race after the cache callback. It is not evidence that the
slot map is permanently wrong: the callback's mapping is correct in the
captured run, while a later kernel observation can be stale or inconsistent.
The temporary route-map probe was removed. The isolated source and binary are
clean again: `llama-moe-cache.cpp` SHA-256
`0afc6fdaf5e9996a6f5694626f4df31b9b0da20ebfd9bee2c3635af9e8fa55dd`,
`ggml-cpu.c` SHA-256
`384cc66d8de1e8c184a02a39301428755fe030adc2cced5c7f39694422ad8355`, and
`llama-completion` SHA-256
`12a9c0fe58e7ebb1bc83eb7c27c06aab5436ed12e22983e605b39341e459d48a`.

Next gate: construct a minimal single-layer `MUL_MAT_ID` map-copy probe that
captures the source map, destination map after the backend copy, and kernel IDs
in one execution. Check graph reuse and force a synchronization only as a
diagnostic. Do not add hierarchical sketches or promote the pager until the
route map and bank execution are deterministic.
## Direct slot-map copy diagnostic (2026-10-17 21:59 UTC)

A diagnostic bypassed the CPU backend's asynchronous slot-map upload with a
direct CPU `memcpy` while keeping the same 4096 MiB cache and default graph
execution. The run still emitted `Paris`, so the asynchronous map-copy call is
not sufficient to explain the mismatch. The diagnostic was removed and the
isolated source was rebuilt to the clean hashes recorded above. The remaining
correctness candidates are the cache-bank view used by `MUL_MAT_ID`, its CPU
kernel/tiled path, or graph scheduling/reuse after the map is copied.

## Mutex diagnostic for callback reentrancy (2026-10-17 22:25 UTC)

An opt-in diagnostic serialized `llama_moe_cache::impl::copy` with a process-local
mutex while preserving the same 4096 MiB CPU-paged configuration. Two sequential
runs both emitted `a` (prompt evaluation 1383.80 ms and 1478.02 ms). Unguarded
runs with the same prompt, seed, model, and cache budget have emitted `Paris`,
`a`, and `__` across otherwise identical invocations. This makes shared mutable
residency state or callback reentrancy a leading explanation for the paged-path
mismatch. It is not yet a correctness fix: the mutex was diagnostic-only and was
removed immediately. The isolated source and binary were restored to clean
hashes: `llama-moe-cache.cpp`
`0afc6fdaf5e9996a6f5694626f4df31b9b0da20ebfd9bee2c3635af9e8fa55dd` and
`llama-completion`
`12a9c0fe58e7ebb1bc83eb7c27c06aab5436ed12e22983e605b39341e459d48a`.

Next gate: identify the specific shared state or reentrant scheduler callback,
then prove deterministic equivalence to full residency before adding hierarchical
expert sketches or treating the pager as an inference result.

## Callback-local scratch-vector probe (2026-10-17 22:27 UTC)

A narrower isolated build moved only the callback's `ids` and `fills` scratch
vectors from shared `impl` state to callback-local state. Two sequential 4096 MiB
runs became deterministic and both emitted `Paris`, but the full-residency control
emits `a`. This separates the failure modes: shared scratch state contributes to
nondeterminism, while a remaining slot-map, cache-bank, or `MUL_MAT_ID` execution
mismatch causes deterministic divergence. The probe was removed and the clean
source/binary hashes were restored.

## Validity correction and exact-baseline race probe (2026-10-17 22:31 UTC)

The earlier mutex and callback-local scratch entries used shortened invocations
that omitted the established cache activation flags (`-ngl 0 -lm mmap
--lazy-mode off --no-warmup --verbose`). Their logs contained no
`llama_moe_cache` statistics, so those particular runs did not exercise the
paged cache and must not be used as evidence.

The exact baseline invocation was rerun against the isolated build. Full
residency (`--moe-cache-mib 0`) emits `a`. Unguarded 4096 MiB paged runs emit
`Paris` and then `a` with cache statistics present. The valid mutex diagnostic
emits `Paris` twice, and the valid callback-local `ids`/`fills` diagnostic emits
`Paris` twice. Therefore serialization or local scratch state removes a source
of nondeterminism but does not restore full-residency equivalence; the remaining
semantic mismatch is still in slot-map, cache-bank, or `MUL_MAT_ID` execution.
All diagnostics were removed and the clean isolated source and binary were
rebuilt.

## Exact-baseline map-copy trace (2026-10-17 22:33 UTC)

A temporary post-copy trace ran under the validated 4096 MiB cache invocation.
For every observed layer-0 callback, the destination slot map read back after
backend synchronization matched the authoritative source map exactly,
byte-for-byte, including the changing slot IDs. The run emitted `Paris` and
reported cache hits/misses, so the cache path was active. The map transfer is
therefore not the corruption point. The trace was removed and the clean source
and binary were rebuilt.

The next experiment must compare the cache-bank view and `MUL_MAT_ID` output
against the corresponding full-residency expert slice in one controlled graph.

## ELIA research program documentation (2026-10-17)

Created the authoritative research record at `/srv/elia_ai/app/research/`.
It includes the proposal, H1-H3 hypotheses, experimental design, four experiment
records, chronological lab notebook, five negative results, four TDDs, benchmark
reports, milestones M0-M3, a preprint draft, and an artifact manifest. The
record distinguishes observed, reproduced, planned, provisional, rejected, and
open evidence. The current conclusion is unchanged: the 4096 MiB paged path is
operational but not yet deterministically equivalent to full residency; the next
gate is a controlled cache-bank versus `MUL_MAT_ID` comparison.

The research index is `/srv/elia_ai/app/research/README.md`. The package contains
no private conversations, credentials, model weights, or generated memory.

## Scheduler split synchronization negative control (2026-10-17 22:58 UTC)

A controlled isolated C1 diagnostic forced synchronization of the previous
backend split before every scheduler split, using the exact Qwen3 prompt and a
5500 MiB CPU MoE cache. The cache allocated 3375 slots (54.9% of the 48-layer
expert population) and reported zero evictions. Three exact repeated runs
emitted `a`, `Paris`, and `a`. The clean source and binary were restored after
the diagnostic; the service was not touched.

This rejects eviction pressure and the tested split-boundary scheduling
condition as sufficient explanations for the C1 nondeterminism. The next gate
remains a single controlled cache-bank view versus source expert
`MUL_MAT_ID` comparison.

## Direct global slot diagnostic (2026-10-17 23:00 UTC)

A 5500 MiB isolated C1 control was changed to assign stable global slots by
layer and expert index, removing runtime LRU slot permutation. Three exact runs
all emitted `Paris` with zero evictions, while C0 emits `a`. Stable slot identity
therefore removes a source of run-to-run variation but does not restore semantic
equivalence. The diagnostic source and binary were restored to the clean hashes.
The next gate remains a source expert versus populated cache-bank view through
the same `MUL_MAT_ID` operation.

## Per-layer bypass diagnostic (2026-10-17 23:06 UTC)

A temporary environment-selectable bypass was used to run the 5500 MiB cache
with the cache-bank view disabled for selected layers. With callback-local
scratch vectors, the baseline emitted `Paris` then `a`; bypassing layer 47 also
emitted `Paris` then `a`. The cache reported zero evictions. The result is
inconclusive because the underlying path remained nondeterministic, so no layer
can be identified as the source of divergence. The isolated source and binary
were restored to clean hashes.


## Single-operation cache-bank permutation probe (2026-10-17 23:20 UTC)

An artifact-only CPU probe constructed Q2_K expert weights in source order and
in a nontrivially permuted cache-bank order, remapped expert IDs, and compared
both through `ggml_mul_mat_id`. With dimensions `[K=256, R=16, experts=8]`, four
experts per row, and nine rows, the complete output vectors matched exactly
(`max_abs=0`, `rms=0`, `exact_mismatches=0`). The CPU backend harness also passed
all three Q2_K `MUL_MAT_ID` reference-versus-tiled cases.

This rejects a generic Q2_K kernel or correctly remapped bank permutation as the
sole explanation for full-generation divergence. It does not validate every
production callback view/stride or graph handoff. Remaining work is to capture
one production callback and consuming graph operation together, including
source/cache checksums, tensor `ne[]`/`nb[]`, IDs, and slot mapping. Probe source,
binary, and logs are isolated under
`/srv/elia_ai/data/.elia-weight-residency-20261017`; production source and
service were unchanged.


## Confirmed production route-ID handoff mismatch (2026-10-17 23:35 UTC)

The isolated runtime trace recorded the callback's layer-1 route
`experts=[68,9,55,114,0,90,48,6]` with
`slots=[13,10,12,15,8,14,11,9]`, while the consuming CPU
`MUL_MAT_ID` operation read `ids=[13,10,12,15,13,14,11,11]`. The fifth and
eighth IDs are stale or duplicated. For the sampled layers, source and bank
checksums matched for gate, up, and down projections, and the CPU selected bank
checksum matched the callback for the first route.

This confirms the immediate blocker is the callback-to-graph route-ID handoff or
graph state reuse. The temporary trace was removed. Clean isolated hashes are
restored: `llama-moe-cache.cpp`
`0afc6fdaf5e9996a6f5694626f4df31b9b0da20ebfd9bee2c3635af9e8fa55dd`,
`ggml-cpu.c`
`384cc66d8de1e8c184a02a39301428755fe030adc2cced5c7f39694422ad8355`, and
`llama-completion`
`12a9c0fe58e7ebb1bc83eb7c27c06aab5436ed12e22983e605b39341e459d48a`.
Next action: trace the slot tensor's lifetime/backend placement, correct stale
ID reuse, and rerun C0/C1 equivalence controls before tiered materialization.


## Destination readback strengthens route-ID finding (2026-10-17 23:50 UTC)

A callback-side readback immediately after the synchronized backend map copy
showed layer-1 source and destination route slots both equal to
[13,10,12,15,8,14,11,9]. The later CPU MUL_MAT_ID operation consumed
[13,10,12,15,13,14,11,11]. The copy callback therefore produces the correct
destination; stale IDs arise afterward in tensor lifetime, split scheduling, or
backend execution. The diagnostic was removed and clean hashes remain restored.

## Forced-copy allocator lifetime diagnostic (2026-10-17 23:55 UTC)

An isolated scheduler patch marked forced-copy destinations as input/output tensors
when the scheduler had one copy, testing whether allocator reuse caused stale slot
IDs. The build passed, but the first exact 5500 MiB run entered a prolonged
core-dump path and was terminated before semantic output. This is recorded as
NR-010 and rejected as a safe fix. The isolated source and binary were restored to
clean hashes; `elia-web.service` was not touched.

## Slot-map/GET_ROWS address alias confirmed (2026-10-18)

An isolated CPU dispatch trace showed the clean path allocating the slot-map copy
and `ffn_moe_slots` GET_ROWS destination at the same data address. The downstream
MUL_MAT_ID read that shared buffer; layer 1 therefore received stale/duplicated
IDs. An isolated `ggml_set_output(slots)` change separated the addresses and
corrected the sampled layer-1 route, but the no-trace 5500 MiB control exceeded
90 seconds without semantic output. This is recorded as NR-011: the alias is
confirmed, while broad output protection is not an acceptable fix. Production
source and `elia-web.service` remain unchanged; clean hashes were restored.


## External ZIP review and documentation corrections (2026-10-18)

An external review assessed the supplied research ZIP as a serious, AI-assisted
research project in progress: documentation and research organization are strong,
but implementation maturity and reproducibility from the documentation-only ZIP
are limited. That core assessment is accurate. The review used an older 74-file
snapshot; the current working tree has 45 current Markdown documents, 11 recorded
negative results, and 0 broken relative links.

The review identified three real editorial defects, now corrected: EXP-005 is
listed in `research/Experimental_Design.md`; H2 includes the confirmed
slot-map/GET_ROWS buffer-alias mechanism and NR-011; and literal escaped
backticks were removed from current EXP-005 and lab-notebook text. Historical `.pre-*` backups remain preserved in the working tree. A curated documentation
release excluding those backups was created on the companion server at
`/srv/elia_research_release_20261018T001036Z.zip`; its SHA-256 is
`73af7c1f72451be76e9342e7d64d315c4877bef93864590f83828cd868752c97`.

The review's main technical recommendations remain active: fix route-ID
correctness, pass C0/C1 equivalence, package source and reproducibility evidence,
then implement and measure the first expert sketch. No production source or
service state changed.

## Targeted slot-map retention rejected (2026-10-18 00:55 UTC)

A narrow scheduler experiment marked only forced slot-map copies as graph
outputs, attempting to prevent allocator aliasing without retaining all
`ffn_moe_slots` outputs. The isolated build completed, but the exact C1 control
failed in the CPU `GET_ROWS` kernel with an out-of-range route ID assertion.
The change was rejected and the clean isolated source/binary were restored.
This shows that extending map-copy lifetime alone is insufficient; the route-ID
tensor itself must be made non-aliasing and preserved through its consuming
`MUL_MAT_ID` operations.

## Forced-copy input/output lifetime rejected (2026-10-18 01:07 UTC)

A second scheduler lifetime arm marked forced slot-map copies as both allocator
inputs and outputs. The isolated build and C0 completed, but exact C1 again
failed at `ggml-cpu/ops.cpp:5434` in `GET_ROWS` with an invalid route ID. The
arm was removed and the clean source/binary restored. Map-copy lifetime alone is
not sufficient; the route-ID tensor dependency must be preserved explicitly.

## GET_ROWS output-lifetime result (2026-10-18 04:38 UTC)

The isolated route-ID experiment tested a downstream ggml_cont copy and then a
narrower graph lifetime boundary. The downstream copy reproduced C0 a but C1
Paris and retained the duplicated final route ID; this is recorded as NR-014.
Marking only the GET_ROWS result with ggml_set_output() and feeding that result
directly to MUL_MAT_ID produced a for both exact C0 and 5500 MiB C1. C1
reported 666 cache hits, 1,254 misses, zero evictions, 5,523 MiB host context,
and 1,738.58 ms prompt evaluation.

This is an isolated artifact result, not a production change. The immediate
alias mechanism is now confirmed, and the single sampled arm restores the
equivalence token. Repeat this arm across representative batches and quantify
the retained output cost before proposing a reviewable source patch. Do not
restart elia-web.service or publish the local documentation commits until that
gate is satisfied.

## Repeat and batch-4 check (2026-10-18 04:49 UTC)

Two exact C1 repeats of the isolated GET_ROWS-output arm both emitted a with
666 hits, 1,254 misses, and zero evictions. A batch-4 C0/C1 comparison also
emitted a on both sides. Batch-4 C1 retained the 5,523 MiB host context and
2.4768 MiB compute buffer, but its log included a common_fit_params warning
before continuing. Treat this as bounded evidence only. The next gate is to
review that memory warning and repeat with representative workloads before
preparing or publishing a production patch.

## Fit-planner warning reviewed (2026-10-18 04:58 UTC)

The batch-4 C1 warning is from common_fit_params: the planner projected
16,230 MiB against a 15,791 MiB target and could not lower the user-fixed
256-token context. Re-running with fit disabled still exited 0 and emitted a,
with 244 hits, 1,240 misses, zero evictions, and the same 5,523 MiB host
context. The route result is stable, but the memory envelope remains above the
planner target. Treat this as diagnostic evidence only; keep production
untouched until the envelope is resolved.

## 4,000 MiB memory-safe arm (2026-10-18 05:05 UTC)

Lowering the isolated cache to 4,000 MiB preserved the route-ID result: exact
and batch-4 C1 both emitted a. The fit planner succeeded without warnings,
projecting 14,728 and 14,730 MiB respectively and leaving 1,062 and 1,060 MiB
free against its 1,024 MiB target. Host memory was 14,727 and 14,729 MiB, with
zero evictions. This is a candidate isolated cache envelope only; production
source and service remain unchanged.

## Server batch probe fix (2026-10-18)

The isolated llama.cpp server's batch-1 startup failure was traced with
`addr2line` to `common_context_can_seq_rm()`: it unconditionally built a
two-token `common_batch` even when the context batch capacity was one. The
isolated source now processes the two-token probe in chunks bounded by
`llama_n_batch(ctx)`. Source backup and patch are retained under
`/srv/elia_ai/data/.elia-weight-residency-20261017/`:

- `llama-src/common/common.cpp.pre-server-batch-fix-20261018`
- `common-context-seq-rm-batch-chunk-20261018.patch`

The rebuilt isolated server reached health with `--batch-size 1
--ubatch-size 1`. Its raw `/completion` check returned `1.5` for `3/4 + 25%`,
but the correct answer is `1`; this is a quality failure. Batch-1 and batch-4
representative synthetic prompts completed without the earlier startup or
route-ID assertion. The batch-4 answer still failed the exact two-bullet
format requirement. The runtime remains isolated; `elia-web.service`, the
production app tree, and deployed binaries were not changed.

## Isolated quality matrix (2026-10-18)

The rebuilt server was exercised on the two-core, 15 GiB research host with
the 11.3 GiB Qwen3-30B-A3B Q2 model. In raw `/completion` mode, short
requests completed and four concurrent requests completed in 51.325 seconds
without the old startup assertion, but answer quality was poor: the raw
arithmetic result was `1.5` instead of `1`, the ball-count result was `200`
instead of `4`, and exact-format/code constraints were not followed. A
roughly 1,800-token prompt was rejected because the fit planner reduced the
effective context to 512 tokens.

Using `/v1/chat/completions` with the model chat template improved behavior:
the two-bullet, ball-count, and Python-expression cases passed, while the
arithmetic case computed `1` but added explanation and hit the output limit.
The current evidence supports the chat-template path for further work, but
not production integration: exact-format reliability, arithmetic brevity,
context capacity, and throughput still need improvement. Evidence is retained
under `/srv/elia_ai/data/.elia-weight-residency-20261017/` in the
`quality-matrix-20261018T0808Z.*` and `chat-quality-20261018T0812Z.*` files.

## Chat-template output controls (2026-10-18)

A follow-up isolated run used `/v1/chat/completions` with the model chat
template, one slot, batch and ubatch 1, and a requested 256-token context.
The process used 13,319,208 KiB RSS and completed five bounded cases without
an assertion: exact arithmetic returned `1`; exact bullets returned `- Blue`
and `- 4`; code returned `7 ** 2`; JSON mode returned `{"answer": 1}`; and
a small recall case returned `ELIA-ORBIT-7319`. Completion times ranged from
5.4 to 19.9 seconds. This supports chat-template plus strict output limits
and structured response mode for short controlled tasks. It does not solve
long-context capacity or general quality. Evidence is in
`chat-controls-20261018T0822Z.json` and `.log` under the isolated data path.
Production remains untouched.

## Quality-preserving speed design (2026-10-18)

We will keep Qwen3-30B-A3B-Q2_K as the target and preserve its output as the
quality authority. The speed design is speculative decoding: a smaller draft
model proposes tokens and llama.cpp's target model verifies them. Accepted
tokens still come from the target, so the draft is an accelerator rather than
a quality replacement. The current 15 GiB, two-core host cannot comfortably
fit target, draft, and useful KV cache together.

The practical sequence is: reuse unchanged conversation prefixes through KV
caching; use GPU or substantially more CPU cores for long prompt prefill; add
a small draft model on a larger-memory host; and keep one long request active
on the current host instead of allowing four-way contention. The frozen quality
set is the gate: target-only and speculative runs must match constrained
answers and structured-output checks. Record time to first token, target decode
speed, accepted draft tokens, and memory high-water mark before considering
production integration. No production service or binary was changed.

### Larger target models

The 30B model is a measured baseline, not the intended maximum. If a larger
model gives better personalized reasoning, it can remain the target authority
while speculative decoding, prefix KV reuse, and faster prefill provide the
speed path. A 32 GiB CPU host may fit some larger low-bit models only with a
small active context and little room for a draft model; 64 GiB or more, or
adequate GPU VRAM, is the safer planning envelope. Candidate size must be
verified from the actual model file and runtime high-water mark.

## Speculative decoding speed probe (2026-10-18)

The Qwen1.5-MoE-A2.7B artifact was loaded as a draft beside the Qwen3-30B
target with four draft tokens per step. Both models fit in the isolated
process and the constrained answers remained correct. On this two-core host
it was not faster: target-only timings for arithmetic, bullets, and code were
7.80, 6.54, and 5.44 seconds; target-plus-draft timings were 16.66, 7.18,
and 5.31 seconds. The draft competes for the same CPU cores, and the first
request pays its startup/prefill cost. Keep speculative decoding for a host
with separate CPU capacity or GPU acceleration. Prioritize persistent prefix
KV reuse and faster target prefill on the current design. Production remains
untouched.

## Prefix KV cache reuse measurement (2026-10-18)

A persistent isolated llama-server with `cache_prompt=true` processed a
396-token first turn in 79.377 seconds. A second turn with the same prefix
and a new user request took 9.392 seconds and reported 392 cached prompt
tokens out of 424. Both returned the expected marker without an assertion.
This is the first measured speed win that preserves the 30B target: keep one
server process alive and reuse unchanged conversation-prefix KV state. The
integration must preserve canonical prompt serialization because changing the
prefix invalidates the affected cache suffix. Evidence is retained in
`prefix-cache-20261018T0850Z.json` and `.log` under the isolated data path.

## Deterministic-first inference planner and bounded repository selection (2026-10-18 11:31 UTC)

The repository-understanding slice is now complete in the remote source at
`/srv/elia_ai/app` and remains separate from production `elia-web.service`:

- `elia/repository_map.py` provides `RepositoryMap.v1`, a read-only,
  metadata-first inventory for an explicit absolute repository root. It records
  components, languages, authority candidates, file fingerprints, skipped
  generated/dependency directories, sensitive-path flags, and scan limits.
  Historical `.pre-`, `.bak-`, and similar artifacts remain visible in the
  map but are excluded from model-facing current-file candidates.
- `RepositorySelection.v1` ranks current, non-sensitive files from question
  path terms, authority priority, and file size. It enforces both a per-file
  limit and an aggregate character budget, and reports skipped categories,
  selected size, candidate paths, and whether scanning was complete. It reads
  metadata only; source contents are read only after selection.
- `read_bundle()` provides `RepositoryBundle.v1` for the selected or explicitly
  named relative UTF-8 files. It rejects symlinks, path traversal, sensitive
  paths, oversized files, and total context overflow instead of silently
  truncating source.
- `elia/inference_plan.py` provides `InferencePlan.v1`. Supported math and
  explicit predicate queries remain deterministic. Lexical memory remains
  source-linked. Repository questions automatically select a bounded bundle,
  then produce a target-model request with separate canonical context and
  question envelopes. The model-facing selection envelope is compact; the
  complete selection remains in the inspectable plan.
- `elia/cli.py` exposes `repo-map`, `repo-select`, `repo-bundle`, and
  `infer-plan`. The existing `think` command remains unchanged.

On the live 554-file app tree, the metadata map took 0.11 seconds in the
previous probe; the current map records 160 current files and 393 historical
backups. The real repository question selected eight safe files totaling 5,390
bytes, produced an 11,544-character model context, and reached
`target_model_authority`/`model_required` without exceeding the 12,000-character
planner budget. A synthetic repository probe selected the expected authority,
source, and documentation paths, excluded one historical backup, rejected a
`.env` bundle, and honored its aggregate budget. No production service was
changed or restarted.

This remains a mapping, selection, and planning foundation. It does not parse
every language, build a dependency graph, apply patches, run commands, or claim
semantic understanding of an entire repository. The next step is supervised
ModelSession integration and broader quality/latency measurement.

## Supervised planner-to-session bridge (2026-10-18 12:13 UTC)

Remote source commit `4f4ce7d` remains the clean selector baseline. The working
slice now adds an explicit bridge in `elia/workbench.py` for the planner's
`ModelInferenceRequest.v1`:

- `ModelSession.run_inference_request()` validates the request schema, authority,
  cache strategy, response limit, and exact system prompt before any endpoint call.
- `prime_context()` pins one bounded context envelope as a user message. It does
  not call the model, so the first question and later questions reuse the same
  stable prefix through the existing loopback `cache_prompt=true` path.
- Reusing the same context reports `context_primed: false`; a changed context is
  refused until the owner calls `reset()`. A failed question does not append a
  user or assistant turn, so retrying preserves the prefix.
- `ModelInferenceResult.v1` returns only the bounded answer and priming flag; it
  does not expose credentials or prompt diagnostics. No command, file executor,
  server lifecycle, or production service integration was added.

An isolated loopback HTTP stub verified the first and second message shapes,
cache flag, context reuse, changed-context refusal, reset behavior, and exactly
two endpoint calls before the refusal. Python compilation and `git diff --check`
passed. Production `elia-web.service` was not changed, restarted, or connected
to this bridge.


## Current two-vCPU host optimization ceiling (2026-10-18 12:58 UTC)

The current Lightsail host exposes one physical Xeon core with two hyperthreads,
15 GiB usable RAM, no swap, and AVX-512 flags. The known-good resident binary
was built with AVX2 and remains the selected runtime.

- The existing research defaults remain `threads=2`, `batch=512`,
  `ubatch=128`, `parallel=1`, `moe-cache=0`, and Flash Attention `auto`.
  Earlier matched probes already established the batch improvement and that
  scheduling/forced Flash Attention did not help.
- A short isolated thread probe preserved the exact first marker and measured
  6.670/3.900 seconds with one thread versus 5.705/3.239 seconds with two
  threads. Keep both exposed hyperthreads for this workload.
- An isolated `GGML_NATIVE=ON` AVX-512 build completed but aborted while loading
  the target model with `double free or corruption (out)`. It was rejected;
  the known-good AVX2 binary was not replaced. The build and logs remain under
  the private research data directory for diagnosis only.
- The useful speed path on this host remains persistent resident inference plus
  stable prefix caching: the earlier matched 396-token prefix took 79.377
  seconds on its first turn and 9.392 seconds on the repeated turn. Larger
  context or speculative decoding remains unsuitable on this two-vCPU host.

No production service, deployed binary, model file, or user data was changed.
`elia-web.service` stayed active throughout the isolated probes.

## Optional supervised resident model service (2026-10-18 14:50 UTC)

The optional Qwen3-30B research adapter is now supervised by systemd from
`/srv/elia_ai/app/deploy/elia-local-model.service`. The unit is linked as
`elia-local-model.service`, binds the model server to `127.0.0.1:19997`, and
uses the known-good AVX2 paged-static binary with the pinned
`Qwen3-30B-A3B-Q2_K.gguf` artifact. It is loopback-only, serves no public
socket, and restricts CORS to `localhost`.

Runtime defaults are two threads, batch 512, physical batch 128, one slot,
2,048-token context, zero MoE cache, Flash Attention `auto`, and reasoning
`off`. systemd restarts failures, gives the model lower CPU and I/O weight than
the web service, applies `MemoryHigh=14G` and `MemoryMax=15G`, keeps private
logs under `/srv/elia_ai/data/.elia-local-model`, and uses no-new-privileges and
read-only system protections. The existing `elia-web.service` unit and public
API were not modified.

Observed after installation: the cold first start reached `/health` after
approximately 81 seconds while mmap pages were faulted in; a subsequent unit
restart reached health in 12 seconds with the file cache warm. A synthetic
chat-completions request returned `ELIA-SMOOTH-OK` in 11.890 seconds, and the
identical repeated request returned it in 1.416 seconds with 34 cached prompt
tokens. `elia-web.service` remained active and its `/health` response stayed
`status=ok`. This is a resident local-model endpoint, not yet a production
web-service route or an automatic action executor; the deterministic ELIA
routes remain the default.

The unit is intended to make the measured quality-capable model available for
the next supervised ModelSession integration. No credentials, private memory,
or external provider were added, and no public model endpoint was exposed.

## Workbench provider discovery repair (2026-10-18 14:55 UTC)

The runtime audit found that `./bin/elia work providers` called a missing
`Workbench.profile_names()` method and crashed with `AttributeError`. The
method now returns sorted configured names and reports `No model profiles
configured.` when the optional profile file is absent; invalid present files
still use the existing validation errors.

Observed verification: the no-config command prints `No model profiles
configured.`; a temporary mode-600 loopback profile listed `local`; a live
`ModelSession` request through the resident model returned
`ELIA-SESSION-OK`; and two `ModelInferenceRequest.v1` calls returned
`ELIA-REQUEST-OK` with the second call reusing the same context
(`context_primed=false`). The temporary profile and workbench store were
removed. `elia-web.service` and its public API were unchanged.

## Candidate Azure deployment and empty-store portability fix (verified 2026-10-18 16:14 UTC)

The owner supplied a separate Azure VM (`elia2`, `4.227.179.93`) as a
candidate ELIA host. Its previously blank 220 GB NVMe disk is now mounted at
`/srv/elia_ai/data`; the authoritative source was copied to
`/srv/elia_ai/app` without private Lightsail runtime data, credentials, or
conversation databases. The current Lightsail services remain the rollback
and authoritative production instance.

The candidate runs enabled system services `elia-web.service` and
`elia-local-model.service`, both bound to loopback. The resident Qwen3-30B-
A3B-Q2_K service uses the pinned llama.cpp b11687 CPU runtime, two threads,
2,048-token context, one slot, reasoning off, and bounded 24 GiB/28 GiB
`MemoryHigh`/`MemoryMax` controls. A candidate-only bearer token protects the
avatar-intent POST route; it was generated on the candidate and is not stored
in this handoff. Candidate `/health`, authenticated avatar intent (safe-stop
when reasoning is not certified), and a live model chat all returned expected
responses.

The first candidate empty-store request exposed a portability bug in
`web_service.py`: `trace_count` was only initialized when a reasoning database
existed, so `/v1/thinking/snapshot` raised `UnboundLocalError` on a new empty
host. The authoritative source now initializes `trace_count=0` before that
optional database check; the pre-edit file is preserved as
`web_service.py.pre-empty-store-20261018.bak`. The corrected file is deployed
on the candidate, where the thinking snapshot now returns `ThinkingGraph.v1`
with zeroed runtime counts. This fix changes no private data and does not
change the Lightsail data store.

## Candidate Azure Workbench local-model session (verified 2026-10-19 00:53 UTC)

The candidate Workbench is connected to the resident loopback model without an
external provider. Its owner-only profile is stored at
`/srv/elia_ai/data/.elia-model-profiles.json` with mode `0600`; the candidate
web environment points `ELIA_MODEL_PROFILES` at that file and supplies the
required local credential variable without storing a provider secret in the
profile. The profile targets the loopback OpenAI-compatible endpoint on
`127.0.0.1:19997` and the resident Qwen3-30B-A3B-Q2_K model.

With the candidate model and web services enabled and active,
`./bin/elia work providers` reported `local`. A synthetic owner-scoped
`ModelSession` executed two `ModelInferenceRequest.v1` requests and returned
`ELIA-SESSION-CANDIDATE-OK` followed by `ELIA-REQUEST-CANDIDATE-OK`. The first
request primed the context (`context_primed=true`); the second reused it
(`context_primed=false`). Model `/health` and web `/health` both returned OK.
The profile and session checks used only synthetic prompts; no private memory,
external provider, or public listener was added.

## Azure staging synthetic baseline comparison (verified 2026-10-19 18:50 UTC)

The existing isolated synthetic baselines were run from the authoritative
source on both Lightsail and the Azure candidate. Each runner creates fresh
temporary stores and removes them on exit; neither runner reads the configured
ELIA data directory, calls a model, or uses private memory.

Both hosts returned identical results:

- Deterministic memory/math baseline: 30/30 cases passed (100%); retrieval
  recall@k and mean reciprocal rank were both 1.0; correction, deletion, math,
  and unsupported-math rejection cases all passed.
- Symbolic reasoning baseline: 17/17 cases passed (100%); proof provenance,
  bounded audits, temporary hypotheses, evidence review, indexed reasoning,
  selective joins, and canonical answer capping all passed.

This verifies source/runtime compatibility for the fixed synthetic set. It does
not establish natural-language quality, production concurrency, or a public
migration. No service was restarted, no private data was copied, and public
routing remained unchanged.

## Azure full-cutover data migration and ingress preparation (verified 2026-10-19 18:56 UTC)

The owner authorized the full Azure cutover scope. A dated Lightsail backup was
created under `/srv/elia_ai/data/.elia-migration-20261019` with owner-only
permissions. The documented JSON export was created and preview-validated; the
SQLite backups were made with the Python SQLite backup API while production
remained online. The Lightsail environment file, bearer token, certificates,
model weights, and conversation credentials were not copied.

The export and database backups were transferred over strict host-key-verified
SSH to the Azure candidate. The memory export was restored into the candidate's
empty store, and the reasoning and workbench stores were restored from their
backups. Numeric metadata matches the source: 3 memories, 4 source events, 2
facts, 1 rule, 1 reasoning trace, and 0 work items. Candidate ThinkingGraph
metadata reports `ThinkingGraph.v1` with 8 nodes and 8 edges. The candidate web
and model services stayed enabled and healthy, and the candidate Workbench
reports `local` when its owner-only profile path is supplied.

Nginx was installed on Azure and configured as an HTTP reverse proxy from port
80 to loopback ELIA on port 8787. Local proxy health returned `status=ok` and
`nginx -t` passed. External port 80 timed out from the workspace while the
server listened on `0.0.0.0:80`; UFW is inactive, so an Azure network-security
inbound rule remains to be added. DNS and TLS were not changed. Lightsail
remains the production rollback host until the Azure network rule, DNS, and
certificate gates are completed.

## Local Qwen request policy (2026-10-19 19:09 UTC)

The authoritative `elia/workbench.py` now keeps the existing loopback
`cache_prompt=true` behavior and adds two local-only controls: temperature `0`
for repeatable responses, and `chat_template_kwargs.enable_thinking=false` for
Qwen3 model IDs. External HTTPS profiles retain the prior temperature and
payload shape. This is defense-in-depth for the supervised Qwen3 service,
whose launcher already uses reasoning off; it does not change deterministic
math, proof, memory, or repository routes. The change is source-only on
Lightsail at this point and has not been deployed to the Azure candidate or
production web service. A reversible ignored pre-edit copy is retained beside
the source. No tests were run.

## Azure fast-model candidate (2026-10-19 19:18 UTC)

The existing owner-authorized `Qwen3-8B-Q4_K_M.gguf` benchmark artifact was
staged on Azure at `/srv/elia_ai/data/.elia-fast-model` with SHA-256
`d98cdcbd03e17ce47681435b5150e34c1417f50b5c0019dd560e4882c5745785`.
A separate `elia-local-fast-model.service` now serves it only on
`127.0.0.1:19998`, with the same two-thread, batch 512/128, one-slot,
reasoning-off settings and an 8 GiB memory ceiling. The existing Qwen3-30B
service remains on `127.0.0.1:19997` as the quality path; the web service was
not changed. Both model services and the web service are active, and Azure
reported about 20 GiB available after the fast model loaded (fast service
current memory about 2.15 GiB at inspection).

The candidate's owner-only model profile now contains `local` for the 30B path
and `local-fast` for the 8B path. The profile file remains mode 0600 and uses
the existing protected local credential environment variable; no credential
value was copied into source or documentation. This creates an explicit
speed/quality choice but does not yet claim a latency or answer-quality win;
that requires a matched comparison. Lightsail production, DNS, and public
Azure ingress remain unchanged.

## Azure balanced-model candidate (2026-10-19 19:23 UTC)

The existing owner-authorized `Qwen3-14B-Q4_K_M.gguf` benchmark artifact was
staged on Azure at `/srv/elia_ai/data/.elia-balanced-model` with SHA-256
`500a8806e85ee9c83f3ae08420295592451379b4f8cf2d0f41c15dffeb6b81f0`.
A separate `elia-local-balanced-model.service` now serves it only on
`127.0.0.1:19999`, with the same two-thread, batch 512/128, one-slot,
reasoning-off settings and a 12 GiB memory ceiling. The service health route
returned `{"status":"ok"}`. At inspection, all three model services and the
web service were active; the balanced process used about 9.7 GiB and Azure
reported about 14 GiB available. This is a candidate resource observation,
not a concurrency or latency result.

The candidate profile now exposes `local-fast` (8B), `local-balanced` (14B),
and `local` (30B). Automatic default switching remains deferred until a
matched held-out latency and quality comparison. Production and public Azure
routing remain unchanged.

## Matched three-tier synthetic comparison (2026-10-19 19:26 UTC)

A bounded synthetic comparison ran sequentially on the Azure candidate through
all three loopback profiles. Each profile received the same synthetic evidence,
the same two questions, `temperature=0`, `max_tokens=120`,
`cache_prompt=true`, and Qwen thinking disabled. No private memory, production
traffic, or external provider was used. The report is retained privately at
`/srv/elia_ai/data/.elia-tier-comparison-20261019/report.json` with SHA-256
`7c1e8e7b2e8d1777dbe0f71c5952731873d053d43963aa9d99f0f6373fe95bc7`.

| Profile | Warmup | Planned-action answer | Completed-summary | Shape result |
| --- | ---: | ---: | ---: | --- |
| `local-fast` / Qwen3-8B | 9.037 s | 8.550 s | 13.707 s | Correct fact; answer array instead of required string |
| `local-balanced` / Qwen3-14B | 19.613 s | 16.513 s | 18.907 s | Correct fact; answer array and boolean uncertainty |
| `local` / Qwen3-30B | 8.512 s | 5.520 s | 6.153 s | Correct fact; two bullets in a string and schema-consistent |

The resident 30B MoE was fastest and the most consistent on this cached
workload, so smaller models are retained as explicit memory/concurrency
fallbacks rather than becoming the default. This is a two-question diagnostic,
not broad natural-language evidence. The inference planner's model prompt was
strengthened to require one JSON object, a string answer, string uncertainty,
and string-array unsupported claims; malformed output remains model data until
a caller validates it.

## Held-out three-tier synthetic comparison (2026-10-19 19:43 UTC)

The same Azure candidate profiles were run sequentially against the existing
30-case frozen synthetic corpus. Each request used the same system prompt,
`temperature=0`, seed 42, `max_tokens=128`, `cache_prompt=true`, and Qwen
thinking disabled. The run used no private memory, conversation history,
active ELIA database, production traffic, or external provider. The private
report is retained at
`/srv/elia_ai/data/.elia-tier-comparison-20261019/heldout-results.json` with
SHA-256
`5a88d5bb611a05b6a9015b063d3c46aa7c26575553dd1c67f61c7091d9e1e830`.

| Profile | Cases | Mean | Median | P95 | Output errors |
| --- | ---: | ---: | ---: | ---: | ---: |
| `local-fast` / Qwen3-8B | 30 | 7.664 s | 6.809 s | 12.248 s | 0 |
| `local-balanced` / Qwen3-14B | 30 | 12.199 s | 11.919 s | 18.948 s | 0 |
| `local` / Qwen3-30B | 30 | 4.264 s | 4.092 s | 6.110 s | 0 |

All 90 responses were non-empty, stopped normally, and kept reasoning out of
the returned content. On this CPU workload the resident 30B MoE is both the
fastest and the most consistent candidate, so it remains the default quality
path. The 8B and 14B services remain explicit fallbacks for memory pressure or
future concurrency experiments. This run measured latency and response shape;
the rubric was not auto-scored, so it does not claim a broad accuracy ranking.
All three model health endpoints returned HTTP 200 after the run, with no
service restart or public routing change.

## Manual rubric review and ELIA contract probe (2026-10-19 19:53 UTC)

A single-agent manual review scored the frozen rubric outputs per case at 0,
1, or 2 points. The owner-only review artifact is stored at
`/srv/elia_ai/data/.elia-tier-comparison-20261019/manual-review.json` with
SHA-256
`9338afb0e6f0f25bc3146df4e455acb4b46c4561e6b645b5e5605cb54ef3d895`.

| Profile | Manual score | Main observed misses |
| --- | ---: | --- |
| `local-fast` / Qwen3-8B | 57/60 (95.0%) | One strict `NO` prefix case; one summary omitted a planned return step |
| `local-balanced` / Qwen3-14B | 57/60 (95.0%) | One invalid intermediate rule inference; one summary-format miss; one abstention omitted numeric values |
| `local` / Qwen3-30B | 54/60 (90.0%) | One strict `NO` prefix case plus three smaller format/detail misses |

This is a narrow, single-evaluator synthetic review and is not a broad
accuracy ranking. To check the strengthened production-shaped prompt, each
tier then received the current `InferencePlanner` JSON contract with synthetic
evidence. All three returned parseable objects with the required string and
array types; the private probe is at
`/srv/elia_ai/data/.elia-tier-comparison-20261019/contract-probe.json` with
SHA-256
`8d36e926701fc8456115741d878d03d08884a80814fae29ff50514c9715849c7`.

The prompt tightening is working for the ELIA contract, so no automatic tier
switch is justified from this corpus. Keep 30B as the default quality path;
retain 8B and 14B as explicit fallbacks. A future improvement should add
caller-side schema validation with one bounded retry before any task-family
routing experiment.

## Bounded structured-output retry (2026-10-19 19:57 UTC)

The authoritative source now validates planner and reviewer JSON at the
Workbench caller and retries a format failure once with a correction prompt.
If the second response is still invalid, ELIA rejects it and saves no reviewed
work item. The change is in source commit `3ffbfca`; the Workbench guide was
updated in `fa6a76d`.

The candidate copy of `elia/workbench.py` matches the source at SHA-256
`73c09e19af5bc255672e7c836362e1ad9700c887d925d2bd9fd21ffce34e8c7e`, with a
reversible pre-edit copy at
`elia/workbench.py.pre-json-retry-20261019` (SHA-256
`1582d1f1a5470c2eb6e9a67e35b2ae16e2a869a80bac4c2da4fd1c584654b1ff`). The
candidate web service was restarted; model and web health endpoints returned
HTTP 200. A synthetic smoke verified exactly two attempts for an invalid-then-
valid response and safe rejection after two invalid responses. Lightsail
production was not restarted and no model, profile, credential, or routing
default changed.

## Candidate two-request concurrency probe (2026-10-19 19:58 UTC)

Two concurrent synthetic requests were sent to each resident loopback tier.
The private report is stored at
`/srv/elia_ai/data/.elia-tier-comparison-20261019/concurrency-probe.json`
with SHA-256
`4ce4d06b0a86fcc6943cc8b303eac7b805293fd9f13c050bec1699e39a2a0d26`.

| Profile | Pair wall time | Request latencies | Results |
| --- | ---: | ---: | --- |
| `local-fast` / Qwen3-8B | 6.256 s | 6.254 / 3.260 s | 2 non-empty normal stops |
| `local-balanced` / Qwen3-14B | 11.025 s | 7.500 / 11.023 s | 2 non-empty normal stops |
| `local` / Qwen3-30B | 4.446 s | 4.444 / 2.356 s | 2 non-empty normal stops |

All model health endpoints returned HTTP 200 after the probe. The host still
reported about 13 GiB available, and no service restarted. This is a bounded
two-request queueing observation, not a capacity limit; it supports retaining
30B as the default and does not justify automatic routing yet.

## Azure public HTTPS activation (2026-10-19 20:23 UTC)

After the owner opened Azure ingress and updated DNS, the candidate origin was
secured with a Let's Encrypt certificate for `elia.c3cloud.org`. Nginx now
redirects HTTP to HTTPS and proxies HTTPS to the loopback ELIA web service.
Public `https://elia.c3cloud.org/` returned HTTP 200 through Cloudflare, and
`/health` returned `{"status":"ok","service":"elia","avatar_intents":true}`.
The origin certificate is valid through 2027-01-17; the certificate renewal
timer is enabled and active, with a deploy hook that reloads Nginx after
renewal. Nginx configuration validation passed. Lightsail production remains
running and was not changed. The public page is still the avatar/Thinking
Graph interface; a conversational chatbox has not been implemented.

## Authenticated chatbox on Azure candidate (2026-10-19 20:29 UTC)

The Azure-backed public ELIA page now includes an owner-authenticated chatbox.
The authoritative source change is commit `252bc40` (`Add authenticated ELIA
chatbox`) in `/srv/elia_ai/app`; the same source files are deployed to the
Azure candidate at `/srv/elia_ai/app` and the candidate `elia-web.service` was
restarted successfully. The public page remains `https://elia.c3cloud.org/`.

The browser submits the existing `ELIA_WEB_TOKEN` once to `POST /v1/session`.
The service compares it without logging it, returns a short-lived `Secure`,
`HttpOnly`, `SameSite=Strict` session cookie, and keeps the session in memory.
The token is not embedded in HTML or JavaScript, and the conversation is kept
only in browser memory. `POST /v1/chat` accepts at most 12 bounded messages,
uses a fixed safety/uncertainty system prompt, and calls the configured
loopback model profile (`local`, the resident 30B service on Azure). The model
credential remains in the protected service environment. No tools, actions,
private memory, or external providers are connected to this chat route.

Observed candidate checks: Python source compilation passed; web service active;
`/health` reports `chat: true`; unauthenticated chat returns HTTP 401; an
authenticated synthetic request returned the exact expected smoke token through
the resident local model; an HTTPS-local reverse-proxy session-cookie smoke
also returned the expected token without a bearer header. Lightsail received the
same source and remains a reversible rollback path. The dated pre-chatbox
backup is `WORKSPACE_HANDOFF.md.pre-chatbox-20261019`; deployed source backups
are named `*.pre-20261019-chatbox`.


## C3Cloud Agent adapter source slice (2026-10-19)

The Lightsail source now includes an authenticated OpenAI-compatible adapter
for C3Cloud Agent: `web_service.py` exposes `/v1/models` and
`/v1/chat/completions`; `elia/c3cloud_agent.py` bounds requests and validates
returned tool names/arguments; `elia/cognitive_loop.py` includes tool choices
inside ELIA's affect/reflection cycle. `docs/C3CLOUD_AGENT_ADAPTER.md` records
setup and data boundaries.

The adapter only proposes C3Cloud workspace tools. File access, edits, and
terminal commands remain in the VS Code extension, with its open-workspace
scope, change previews, and approval prompts. The owner approved sending
selected conversation, relevant memory, and requested workspace context to the
Azure ELIA model. At this source-only checkpoint Azure had not yet been changed. The later
owner-authorized deployment and endpoint verification are recorded in the
following section. No tests, model calls, service restarts, or deployment
actions were run for that source-only checkpoint.

At that checkpoint, the next action was owner review and a deployment decision;
the candidate endpoint was later enabled after explicit authorization. C3Cloud
Agent mode is required because this adapter does not stream.


## C3Cloud Agent adapter on Azure candidate (verified 2026-10-19 23:47 UTC)

The authenticated OpenAI-compatible Agent adapter is deployed at the public
Azure candidate `https://elia.c3cloud.org/v1`. Azure `elia-web.service` was
restarted and is active; loopback `/health` returns `status=ok`. Authenticated
`GET /v1/models` returns `elia-agent`; unauthenticated model discovery and chat
completion return 401 locally, and public unauthenticated model discovery also
returns 401. Source/runtime SHA-256 values match for `web_service.py`
(`b0270eecacec41f525d2c13d41406c2760ffd4889c605e37b3dc08617b68179f`),
`elia/cognitive_loop.py`
(`d1d2ba03950440b84ec26df5f2d9d03caef45ae13426d05184cd79ed68e55ae3`), and
`elia/c3cloud_agent.py`
(`a81420aed19808ae9fcb5016e0832780081168aee90766cab866b2668c74b829`).

A synthetic ordinary chat returned HTTP 200 in 31.61 seconds. The first
synthetic tool proposal returned 503. Review found that a valid `use_tools`
reflection could omit prose `reply` but the core validator required one. The
validator now accepts a bounded non-empty tool call list without `reply` while
the adapter still validates supplied tool names and argument schemas. A repeat
synthetic probe returned HTTP 200 with `probe_read_only` in 44.34 seconds. No
workspace content was sent, and the proposed function was not executed. These
checks do not establish full C3Cloud extension round-trip or general accuracy;
latency remains high. Use Agent mode because streaming is unsupported.

Backups: Azure `web_service.py.pre-c3cloud-agent-20261019`,
`elia/cognitive_loop.py.pre-c3cloud-agent-20261019`, and
`elia/cognitive_loop.py.pre-agent-tool-only-20261019`; Lightsail source backup
`elia/cognitive_loop.py.pre-agent-tool-only-20261019`. The candidate only was
restarted; Lightsail service remains untouched as rollback. No test suite or
build was run. Task: `elia-c3cloud-agent-adapter-20261020`.

## Agent malformed JSON recovery (verified 2026-10-20 01:54 UTC)

The owner reported C3Code Agent error category `model_response_invalid_json`.
The prior code re-raised malformed structured JSON whenever workspace tools
were available, so the previous one-pass answer fallback covered Chat mode only.

The source now permits one answer-only recovery generation for an Agent turn
when the integrated response is syntactically invalid JSON. The fallback prompt
contains no workspace tool catalog and ELIA fixes the recovered choice to
`answer`, so recovery cannot produce a workspace tool call. Valid but unusable
reflection or tool decisions remain fail-closed. A malformed fallback remains a
safe categorized error.

Azure runtime `elia/cognitive_loop.py` matches Lightsail source SHA-256
`5cd59c05e7b67715b67fd0496f7f980942d38cb219934674a80083b7324efdf1`. The prior
Azure file is retained at
`/srv/elia_ai/app/elia/cognitive_loop.py.pre-agent-invalid-json-fallback-20261020`
with mode 640 and SHA-256
`d1d2ba03950440b84ec26df5f2d9d03caef45ae13426d05184cd79ed68e55ae3`. Azure
`elia-web.service` is active; loopback and public health return `ok`. No tests
or authenticated chat requests were run. The owner should retry in Agent mode
to confirm end-to-end recovery.


## Native 32K context on the active Azure model (verified 2026-10-20 02:09 UTC)

The active `local` profile maps to the Azure Qwen3-30B-A3B-Q2_K model. The
Azure-only `/etc/systemd/system/elia-local-model.service` now sets
`--ctx-size 32768`, up from 2048, while retaining one parallel slot, Flash
Attention auto mode, and the existing request prompt cache. The unit was backed
up at `/etc/systemd/system/elia-local-model.service.pre-32768-context-20261020`
with original SHA-256
`5f0dfe253fde1e014b1b2c2151cfd0506f8bcd9a499485f0c6b8f10fa51ca2c1`; the
updated unit SHA-256 is
`76bdfc0ec24501b62f77284f37bc3d8fbb08daad18210e6ab514bcfea212708e`. Only
`elia-local-model.service` was restarted. It is active, loopback `/health`
returned HTTP 200, and `/props` reports `n_ctx=32768`. Its observed memory
peak after restart was about 13.1 GB under the 28 GiB service limit.

The Azure 8B and 14B model services remain at 2048 tokens. The Lightsail
source unit `deploy/elia-local-model.service` remains at 2048 because its
`MemoryHigh=14G` and `MemoryMax=15G` are sized for a separate, smaller host.
C3Code retains its 24-message history; the backend still uses
`cache_prompt=True` and buffers completions (`stream=False`). No tests or
authenticated chat were run, so real-task quality and latency at 32K remain
unmeasured. Longer prompts can take longer to prefill. Next: owner should try a
difficult task and report observed context utility and response time.

## Azure Agent timeout health follow-up (verified 2026-10-20 07:00 UTC)

After the synthetic C3Code Agent-shaped request returned HTTP 503 with the
safe `model_service_timeout` category, strict-pinned SSH access to the Azure
candidate was restored and the live services were checked. `elia-web` and
`elia-local-model` are active. Loopback health endpoints for the web service,
30B model, 8B fallback, and 14B fallback all returned `status: ok`. The active
30B unit remains the owner-approved 32,768-token, two-thread,
512/128-batch configuration with a 180-second model-server timeout. The web
adapter keeps its 90-second upstream request timeout and `cache_prompt=true`.

Timing-only inspection found no model prompt/evaluation counters in the model
journal or its restricted log for the failed request; the web journal records
only the 503 access line. No source, model, service configuration, private
prompt, conversation, credential, or workspace content was changed or read.
The prior cold synthetic prefill measurement (about 85 seconds for 2,174
30B tokens on the two-vCPU/one-core Azure host) remains the supported
explanation for the full Agent timeout. No further source-side optimization is
justified by this run while preserving the complete 24-message history and
32K context. The next end-to-end check is an owner retry in the current C3Code
window, preferably as a same-session Agent turn where the model prefix cache
can be reused.

## Owner-style Agent retry (verified 2026-10-20 07:13 UTC)

At the owner's request, a bounded synthetic retry used the deployed
OpenAI-compatible Agent endpoint with 24 total messages and all 12 current
C3Code workspace-tool schemas. The final synthetic user turn requested the
exact answer `READY` and did not require a workspace action. Azure returned
HTTP 200 in 28.735 seconds; the answer was exactly `READY`, with no tool calls.

This confirms the full Agent path is operational and preserves the complete
history and tool contract, but its cold/full-turn latency remains above the
eight-second target. The retry used only synthetic messages and did not read or
send private conversation, workspace content, credentials, or memory. No
source, model, service configuration, or runtime setting changed. A same
session repeat may be faster when the model prefix cache is reusable; the
current result does not justify switching the default 30B quality path without
a measured quality comparison.

## Agent tier routing probe (verified 2026-10-20 07:26 UTC)

The same synthetic Agent-shaped payload was sent to the Azure model tiers. It
contained 24 messages and all 12 current C3Code workspace-tool schemas; the
serialized request was 2,259 tokens. The 8B `local-fast` service rejected it
immediately because its configured context is 2,048 tokens. The 30B result for
the full payload was the earlier HTTP 200 `READY` response in 28.735 seconds.

For a compact comparison, the 8B service received the same 24 synthetic
messages with the workspace-tool schemas removed. It returned HTTP 200 with
the exact `READY` answer in 24.761 seconds cold and 0.362 seconds on a repeat
with prompt caching. This makes the 8B tier suitable for compact or repeated
turns, while the full tool-enabled Agent contract remains on the 30B tier.
No production routing, source, model, or service configuration changed. The
probe used synthetic data only and did not inspect or send private content.

## Owner-style 8B speed test (verified 2026-10-20 07:36 UTC)

The existing 8B `local-fast` route was measured through the authenticated
Azure C3Code Agent endpoint with the current 12-tool schema attached. Synthetic
quick requests returned HTTP 200 with no tool calls: a fixed greeting took
0.013 seconds, a short factual question took 3.541 seconds, a short arithmetic
question took 2.844 seconds, and a repeated factual question took 3.492
seconds. The quick route selected the 8B model for the factual and arithmetic
requests; the greeting was handled by the fixed reply path.

These are short synthetic turn measurements, not full Agent workspace latency.
They show that 8B is suitable for concise quick replies on the current route.
No private conversation, workspace content, credentials, source, model, or
service configuration was changed.

## C3Code Chat/Agent model-tier routing (2026-10-20)

The owner requested C3Code Chat to use the existing `local-fast` Qwen3-8B
profile and tool-enabled Agent mode to use the `local` Qwen3-30B profile. The
Lightsail source now applies that split based on the presence of workspace-tool
schemas. Tool-bearing Agent requests bypass the short-answer path, so every
model-backed Agent round stays on 30B. Chat preserves system/developer
instructions and the newest messages within a 6,000-character budget; older
context may be omitted, and an oversized required prompt fails explicitly
rather than falling back to 30B.

The change is source-only. The active ELIA service was not restarted, no Azure
candidate files were changed, and no live routing result has been verified.
The public `/health` endpoint returned `status: ok`, which does not establish
that the new route is deployed. The existing remote worktree had unrelated
uncommitted changes; they were preserved. Exact pre-edit backups were created
for `web_service.py`, `elia/c3cloud_agent.py`, this handoff, and
`docs/C3CLOUD_AGENT_ADAPTER.md`. No tests were run, per the project
contributor instructions.

Next: the owner must authorize any Azure candidate/live deployment and an
authenticated synthetic Chat/Agent check before this routing can be called live.

## ELIA access-route verification (2026-10-20)

The companion workspace reached this Lightsail source host using strict,
pinned SSH host-key checking. `elia-web.service` was active and its loopback
`/health` endpoint returned `status: ok`; no service restart was performed.

The public `elia.c3cloud.org` endpoint is Cloudflare-proxied, so its successful
HTTPS health response does not verify an origin VM deployment route. The
historical Azure candidate `4.227.179.93` (`mike`) rejected strict SSH from
both the companion workspace and this Lightsail host because its current
ED25519 host key is not pinned in either machine's current or historical
`known_hosts`. The Azure portal in the companion browser requires interactive
sign-in. No Azure credentials were supplied or used.

Before deployment to Azure, the owner must compare the candidate's current
host-key fingerprint against an authenticated Azure console or other
independently trusted source and provision the matching SSH private key
through an approved local secret-safe route. Then persist a host-specific pin
in a dedicated known-hosts file and use `BatchMode=yes` with
`StrictHostKeyChecking=yes`. Do not trust `ssh-keyscan` output by itself,
disable host-key checking, or deploy through Cloudflare-resolved addresses.
Until that preflight succeeds, the Chat/Agent routing change remains
source-only and Azure must not be changed.
