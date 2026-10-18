# GET_ROWS output lifetime candidate patch

**Status:** Reviewable isolated candidate; not deployed

## Scope

The production ELIA app repository does not include the llama.cpp C++ source.
The candidate patch targets the isolated source copy at
/srv/elia_ai/data/.elia-weight-residency-20261017/llama-src/src/llama-graph.cpp.

The patch gives the MoE cache lookup result its own allocator lifetime with
ggml_set_output(lookup) and feeds that tensor directly to MUL_MAT_ID. It also
pins the lookup result to the cache backend before graph allocation. This
prevents the observed GET_ROWS destination/slot-map address alias.

## Evidence

The isolated candidate produced `a` for:

- exact C0 full residency and exact C1 at 5,500 MiB;
- two repeated exact C1 runs at 5,500 MiB;
- batch-4 C0 and C1 at 5,500 MiB;
- exact and batch-4 C1 at 4,000 MiB.

The 4,000 MiB arm passed the fit planner, projecting 14,728–14,730 MiB and
leaving 1,060–1,062 MiB free. The 5,000/5,500 MiB arms exceeded the planner's
requested free-memory margin.

## Limits

This is a source-review artifact, not a production change. The app service was
not restarted, the patch was not applied to the deployed runtime, and the
patch has not been published to the upstream repository. Broader workloads and
a full C++ build from the production source tree remain required before use.

The patch SHA-256 is recorded with the isolated artifact:
3ae02a1cf0243493fc260d73b6309d78af37f2daa36f16b761788fa67a93a31c.

## Integration boundary

The running service is started by `elia-web.service` with:

    /usr/bin/python3 /srv/elia_ai/app/web_service.py

The tracked app tree contains Python application and research code, but no
llama.cpp C++ source, native llama library, or build definition for the
isolated `llama-graph.cpp` candidate. Therefore this commit documents the
candidate and its evidence; it does not change the binary used by the live
service. Any future integration must first identify and claim the authoritative
llama.cpp source and build pipeline, apply the patch there, build a replacement
runtime, and run the broader workload gate before a deployment decision.

## Experimental source provenance

The authorized artifact contains the complete experimental source tree at
`/srv/elia_ai/data/.elia-weight-residency-20261017/llama-src`. The CMake build
caches point directly to that directory and use Ninja in Release mode with the
artifact's `zig-cxx` wrapper. The captured configuration reports
`llama.cpp 0.7.0-dev`.

The unmodified baseline file has SHA-256
`bf88d8336a7ccecb7c169b59ccdccff96dcfd94c5774be921062f5da13c350ae`. That
hash matches the same file inside the artifact's `llama-src.tar.gz`, whose root
directory is `llama.cpp-b11687`. The companion binary logs identify the
matching release build as `b11687-c80475452`. The official release record maps
`b11687` to upstream commit `c804754`:
https://github.com/ggml-org/llama.cpp/releases/tag/b11687

The source directory has no `.git` metadata because it was unpacked, but the
archive, baseline hash, release name, and build record pin the experiment to
that upstream release. The candidate source is that baseline plus the
20-line GET_ROWS lifetime patch; its SHA-256 is
`5e7d03e404d21ef476c769e12b8fd4264aa0719ffad7ecdcb8df0569e0f32936`.

## Representative workload gate (2026-10-18)

A broader isolated gate used the pinned `b11687` / `c804754` source lineage,
`Qwen3-30B-A3B-Q2_K.gguf`, two CPU threads, context 256, deterministic
sampling (`temperature 0`, seed 42), and a 4,000 MiB MoE cache. The candidate
binary was run with batch 1 and batch 4 controls; the live ELIA service was not
used or restarted.

- Sparse-memory prompt, candidate cache at batch 1: completed with exit code 0;
  total time 42,300.35 ms.
- Route-count prompt, candidate cache at batch 4: completed with exit code 0;
  total time 12,082.60 ms.
- Two-bullets prompt, candidate cache at batch 4: failed with
  `GGML_ASSERT(i01 >= 0 && i01 < ne01)` at `ggml/src/ggml-cpu/ops.cpp:5434`.
  The process was stopped after the assertion repeated and did not produce a
  valid completion.
- Matching full-residency control with the same two-bullets prompt and batch 4:
  completed with exit code 0 in 6,823.99 ms.

The matching control separates this result from a general workload or model
failure: the 4,000 MiB candidate passes the two smaller controls but is not
robust for this representative prompt. The GET_ROWS lifetime candidate is
therefore not deployment-ready. The next investigation should trace the
expert-index bounds failure under batch-4 cache residency, then rerun this
same control matrix after any source change.

Captured logs are retained in
`/srv/elia_ai/data/.elia-weight-residency-20261017/`:

- `representative2-sparse-memory-C4000-B1-20261018.log`
- `representative2-route-count-C4000-B4-20261018.log`
- `representative2-two-bullets-C4000-B4-20261018.log`
- `representative3-two-bullets-C0-B4-20261018.log`

No production source, service configuration, deployed binary, or running
service was changed by this gate.

### Batch-size narrowing follow-up

The same representative two-bullets prompt passes with the candidate at the
same 4,000 MiB cache and batch 1: exit code 0, total time 9,241.15 ms. It
crashes at batch 4 while the full-residency batch-4 control succeeds. This
narrows the open failure to the interaction between the paged cache and
batch-4 scheduling or index materialization; the generic assertion site alone
does not identify which `GET_ROWS` node supplied the invalid index. The batch-1
log is `representative4-two-bullets-C4000-B1-20261018.log` in the isolated
artifact. No source or runtime change was made for this narrowing run.

### Verbose scheduling follow-up

A verbose repeat confirmed that the bounds assertion occurs immediately after
scheduler graph reallocation (`nodes = 3464`, `splits = 49`) and before the
layer-0 slot-map callback completes. The assertion is in the generic float
`GET_ROWS` implementation at `ggml/src/ggml-cpu/ops.cpp:5434`; this run did not
identify the exact tensor node that supplied the invalid index. The run was
terminated after the repeated assertion and is retained as
`representative5-two-bullets-C4000-B4-verbose-20261018.log`. This is diagnostic
evidence only; the isolated candidate source and production runtime remain
unchanged.

### Route-ID corruption diagnostic (2026-10-18)

Temporary logging in the isolated `ggml` CPU `GET_ROWS` implementation
identified the exact failing lookup during the representative batch-4 run:

- destination: `ffn_moe_slots-0`;
- source map: `CPU#moe_cache.slot_map-0#0`;
- ID source: `ffn_moe_topk-0 (cont) (reshaped)`;
- observed invalid IDs: `1149` and `1151`;
- valid source row count: `ne01 = 128`.

The values are cache-slot numbers, not valid expert IDs. This proves that the
layer-0 routing-ID buffer is being overwritten or aliased with cache-slot data
under batch-4 paged execution. The diagnostic source was restored afterward;
the clean candidate hashes remain the recorded `llama-graph.cpp` candidate hash
and the original `ops.cpp` hash.

A follow-up isolated arm marked the selected-ID tensor itself as a graph output.
It avoided the immediate assertion but failed to produce a response within the
bounded run, so it is rejected as an operational fix. The captured run is
`representative7-two-bullets-C4000-B4-route-id-output-20261018.log`. The next
fix must separate the routing-ID lifetime from cache-slot materialization
without retaining every layers ID tensor for the whole graph.


### Narrow force-copy follow-up

A narrower arm called `ggml_backend_sched_set_tensor_force_copy()` for the
selected-ID tensor at the cache boundary, without marking all layer IDs as
graph outputs. It still produced the same layer-0 `GET_ROWS` bounds assertion
under batch 4 and did not complete within the bounded run. This rejects force
copy alone as the fix. The isolated source was restored to the clean candidate
hash after the run; the captured log is
`representative8-two-bullets-C4000-B4-force-copy-id-20261018.log`.


### Route-ID restoration candidate (2026-10-18)

A narrower fix now passes the previously failing workload. The cache callback
already captures the authoritative selected expert IDs in its private `ids`
vector. After updating and synchronizing the slot map, the candidate writes
that captured vector back into the `GET_ROWS` input tensor before the lookup
executes. This restores the routing IDs without marking every layer's tensor
as a graph output.

The exact isolated diff is retained at
`/srv/elia_ai/data/.elia-weight-residency-20261017/route-id-restore-after-cache.patch`
with SHA-256
`ad93da2e4fa5d72847281e9fe8e1b72679a54dffc468a1b7ee0cb7b85d9c44b2`. The
modified `llama-moe-cache.cpp` hash is
`a29e7dafaa269f8cc985b5ec4adb18bdd2c36e4ad3608ec24cacbb999e144c01`; the
pre-change baseline is preserved beside it with hash
`0afc6fdaf5e9996a6f5694626f4df31b9b0da20ebfd9bee2c3635af9e8fa55dd`.

The pinned isolated binary produced these results with the Qwen3-30B-A3B
quantized model, deterministic sampling, two CPU threads, and a 4,000 MiB
MoE cache:

- Representative two-bullets prompt, batch 4: exit code 0 in 12,501.72 ms.
- Repeat of the same batch-4 prompt: exit code 0 in 8,581.54 ms.
- Verbose repeat: exit code 0 in 8,618.59 ms; no `GGML_ASSERT`; 7,651 cache
  hits, 4,292 misses, and 1,838 evictions.
- Sparse-memory prompt, batch 1: exit code 0 in 13,911.92 ms.
- Route-count prompt, batch 4: exit code 0 in 12,308.84 ms.
- Two-bullets prompt, batch 1: exit code 0 in 9,318.73 ms.
- Matching full-residency control, batch 4: exit code 0 in 6,844.12 ms.

This is the first isolated candidate to pass the broader batch-4 gate after the
route-ID corruption was identified. It remains a reviewable experimental patch:
broader stress coverage, allocator/backend review, and a full build/integration
review are still required before any deployment or publication. The live ELIA
service and production app source were not changed. Logs are retained in the
owner-authorized isolated artifact under the `representative9` through
`representative15` names.


### Batch-size stress follow-up

The route-ID restoration candidate also passed the same representative
two-bullets prompt at larger micro-batches with the 4,000 MiB cache:

- batch 2: exit code 0, no assertions, total time 10,114.70 ms;
- batch 8: exit code 0, no assertions, total time 8,892.46 ms.

These runs extend the passing matrix beyond the original batch-4 gate. They
remain isolated evidence; lower cache budgets, longer contexts, other model
shapes, and production integration still require separate review. Logs are
`representative-stress-two-bullets-C4000-B2-restore-20261018.log` and
`representative-stress-two-bullets-C4000-B8-restore-20261018.log`.


### Cache-budget boundary follow-up

The route-ID restoration candidate passed the representative batch-4 prompt at
these tighter cache budgets, with context 1024 where shown:

- 3,000 MiB, context 256: exit code 0, no assertions, total time 8,796.51 ms;
- 2,000 MiB, context 256: exit code 0, no assertions, total time 9,068.88 ms;
- 3,000 MiB, context 512: exit code 0, no assertions, total time 8,734.84 ms;
- 3,000 MiB, context 1024: exit code 0, no assertions, total time 8,882.94 ms;
- 1,000 MiB, context 1024: exit code 0, no assertions, total time 9,978.44 ms;
- 500 MiB, context 1024: exit code 0, no assertions, total time 10,671.54 ms;
- 256 MiB, context 1024: exit code 0, no assertions, total time 11,102.69 ms.

At 128 MiB and context 1024, the bounded run did not produce a completion or
a terminal diagnostic before it was stopped. That is an unresolved lower-bound
case, not a claimed pass or a confirmed crash. The logs are retained under the
`representative-stress-two-bullets-C*` names in the isolated artifact.

### 128 MiB boundary clarification (2026-10-18)

The earlier 128 MiB result was incomplete. Fresh bounded runs with the same
route-ID restoration candidate and context 1024 produced a split result:

- batch 1, four generated tokens: exit code 0; prompt and generation completed
  in 5,478.02 ms total at about 3.1 tokens/s prompt and 3.2 tokens/s
  generation;
- batch 4, four generated tokens: reproduced an expert-index failure in
  `ggml-cpu.c` (`id=97`, `n_expert=77`) while reading
  `ffn_moe_slots-1 (reshaped)`; the bounded process was stopped after the
  diagnostic and produced no completion.

This establishes that 128 MiB is usable for a narrow batch-1 case but is below
the safe operating floor for this batch-4 workload. The artifact logs are
`representative-stress-two-bullets-C128-B1-N1024-restore-fresh-20261018.log`
and `representative-stress-two-bullets-C128-B4-N1024-restore-fresh-20261018.log`.
No production source or service was changed.

### Varied workload at the 256 MiB boundary (2026-10-18)

A longer synthetic fact-constrained prompt was run with the route-ID
restoration candidate at 256 MiB cache, context 1024, batch 4, two CPU
threads, and a 16-token output cap. The run completed its prompt and
sampling phases without a routing assertion; the retained log reports 122
prompt tokens at 3.97 tokens/s, 15 generation steps at 3.10 tokens/s, and
35,561.38 ms total.

The execution result and answer quality must be reported separately. The
model began with an incomplete statement ("The cache size is 128 MiB. The
smallest safe cache is") instead of returning the requested three fact-only
bullets. This is a plumbing pass but a response-quality failure for the
synthetic task. The log is
`varied-synthetic-C256-B4-N1024-restore-20261018.log`. No production source
or service changed.

### Frozen synthetic quality set: pager stability versus answer quality (2026-10-18)

Eight synthetic prompts were run independently with the route-ID restoration
candidate at 256 MiB MoE cache, context 1024, batch 4, two CPU threads,
reasoning disabled, and a 64-token output cap. All eight processes returned
exit code 0 and produced performance summaries; no routing assertion or
expert-index failure occurred. Total times were 25,500.90, 27,075.28,
28,008.30, 29,717.24, 25,351.30, 27,964.48, 27,041.24, and 26,184.58 ms
(mean 27,105.42 ms).

This is an execution-stability pass, not a model-quality pass. In raw
one-shot CLI mode, arithmetic and simple yes/no reasoning contained the right
facts but often repeated them; exact two-bullet formatting was not reliable;
the unknown-owner case began with the correct `No` but continued into prompt
text; the memory-retrieval case included the facts but added unrelated meta
text; and the code case did not return the requested function. A follow-up
chat-template run also stopped inside a reasoning block before a clean answer.
These results indicate that the pager is stable while the current harness and
model-serving protocol still need an application-level answer-quality gate.
The frozen prompts and logs are retained as `quality-Q01-20261018.log` through
`quality-Q08-20261018.log`, with the run summary in
`quality-set-20261018-summary.txt`. No private data, production source, or
live service was accessed or changed.

### Loopback server-protocol integration check (2026-10-18)

The repaired binary was also exercised through its isolated
OpenAI-compatible `llama-server` endpoint on loopback port 19877, using one
slot, context 1024, batch 4, two CPU threads, a 256 MiB MoE cache, and
reasoning disabled. The server reached `/health` successfully, but the first
chat-completions request crashed in the server worker with the same
`GGML_ASSERT(i01 >= 0 && i01 < ne01)` bounds failure previously seen in the
paged route. The server and request processes were then stopped. The retained
log is `llama-server-quality-20261018.log`.

This is an integration failure, not a production incident: the server was
bound to loopback, ELIA's live service was not restarted or modified, and no
private data was sent. The raw `llama-completion` stability passes therefore
do not establish server-mode safety. The candidate needs a server-mode
reproduction and fix, or a documented serving constraint, before application
integration.

### Server-mode full-cache control (2026-10-18)

A full-cache loopback control used the same server settings and synthetic chat
request as the 256 MiB test, but with a 4,000 MiB MoE cache on port 19878. The
server reached `/health`, processed the prompt to 60 of 60 prompt tokens, and
then hit the same `GGML_ASSERT(i01 >= 0 && i01 < ne01)` failure. The client
received no response before its 90-second timeout; the isolated server was
stopped afterward. The retained log is
`llama-server-quality-C4000-20261018.log`.

Because the full-cache control also fails, this is not currently explained by
cache eviction alone. The discrepancy is between the raw completion path,
which has passing isolated cases, and the server path, which fails even with
full residency. Server-mode route-ID lifetime or batching remains unresolved;
no application integration or production service change was attempted.

### Server raw-completion control (2026-10-18)

The isolated server was started with Jinja disabled and a 4,000 MiB MoE
cache, then sent a raw `/completion` request rather than a chat request. It
processed 28 of 29 prompt tokens at about 0.40 tokens/s before hitting the
same `GGML_ASSERT(i01 >= 0 && i01 < ne01)` failure; the client timed out after
90 seconds and the server was stopped. The log is
`llama-server-raw-C4000-20261018.log`.

This rules out chat-template formatting as the only cause. The current
route-ID restoration candidate passes selected raw `llama-completion` runs but
fails through the `llama-server` request path even with full residency. The
server graph/batching path remains a separate unresolved integration target;
no production service or app source was changed.

### Server batch-1 control (2026-10-18)

A loopback full-cache server was started with logical and physical batch size
1 to test whether the route failure could be avoided by serializing batches.
Before becoming ready, the server reported
`common.cpp:2249: get_sub_batch: failed to add token 0 at index 1 (error -1, n = 2)`;
no request result was obtained and the process was stopped. This is a server
sub-batching limitation in the current isolated build, not a production
service change. Batch-1 server mode is therefore not a usable workaround for
the unresolved server route-ID failure.

### Server batch probe fix (2026-10-18)

The batch-1 server control initially aborted during startup because
`common_context_can_seq_rm()` always evaluated a two-token capability probe in
one `common_batch`, while a context configured with `--batch-size 1` can hold
only one entry. The isolated source at
`/srv/elia_ai/data/.elia-weight-residency-20261017/llama-src/common/common.cpp`
now processes that fixed two-token probe in chunks no larger than
`llama_n_batch(ctx)`. The original source remains at
`common.cpp.pre-server-batch-fix-20261018`; the reviewable diff is
`common-context-seq-rm-batch-chunk-20261018.patch`.

The isolated `llama-server` target rebuilt successfully. With the candidate
GET_ROWS lifetime patch and a 4,000 MiB MoE cache, a one-slot server reached
`/health` at logical and physical batch size 1. The raw `/completion` check
returned `1.5` for `3/4 + 25%`, but the correct answer is `1`, so that result
is a quality failure. A batch-1 representative two-bullet request completed
without the old startup or route-ID assertion. A batch-4 representative
two-bullet request also completed without an assertion; its answer still
failed the exact formatting requirement, so stability and answer quality
remain separate gates. No production source, deployed binary, or
`elia-web.service` was changed.
### Isolated quality matrix (2026-10-18)

A bounded matrix was run against the rebuilt isolated server using
`Qwen3-30B-A3B-Q2_K.gguf` on the two-core, 15 GiB research host. With raw
`/completion`, the server reported health and completed all short requests,
but the outputs were not reliable: the arithmetic answer was `1.5` instead
of `1`, the ball-count answer was `200` instead of `4`, and the exact-format
and code requests did not satisfy their constraints. Four concurrent raw
requests completed in 51.325 seconds without the old assertion. The
approximately 1,800-token recall prompt was rejected because the memory-fit
planner reduced the effective context to 512 tokens. The startup log recorded
that fit warning; the model still loaded and served requests.

The same isolated binary was then tested through `/v1/chat/completions` with
its chat template, one slot, and a 512-token context. The instruction,
ball-count, and Python-expression cases passed their requested outputs
(`- Blue`, `- 4`; `3`; and `7 ** 2`). The arithmetic case computed `1` but
added an explanation and hit the 32-token limit. These results show that
the chat-template path is substantially better for instruction following,
while exact-format reliability, arithmetic brevity, context capacity, and
throughput remain open quality gates.

Evidence is retained in the isolated data directory:
`quality-matrix-20261018T0808Z.json`, `quality-matrix-20261018T0808Z.log`,
`chat-quality-20261018T0812Z.json`, and `chat-quality-20261018T0812Z.log`.
No production source, deployed binary, or `elia-web.service` was changed.
### Chat-template output controls (2026-10-18)

A follow-up isolated run used the model's `/v1/chat/completions` endpoint with
its chat template, one slot, logical and physical batch size 1, a requested
256-token context, and strict prompts. The process reached health and used
13,319,208 KiB RSS on the two-core, 15 GiB host. Five bounded cases passed:
constrained arithmetic returned exactly `1`; two bullets returned exactly
`- Blue` and `- 4`; code returned exactly `7 ** 2`; JSON mode returned
`{"answer": 1}`; and a 96-token small recall prompt returned
`ELIA-ORBIT-7319`. Completion times ranged from 5.4 to 19.9 seconds. No
assertion or request error occurred.

This is a useful isolated control pattern: use the chat-template endpoint,
small explicit output limits, and structured response mode where a caller
needs exact output. It does not solve long-context capacity or general
quality; the 256-token envelope is suitable for short controlled tasks only.
Evidence is retained as `chat-controls-20261018T0822Z.json` and
`chat-controls-20261018T0822Z.log` in the isolated data directory.
Production remains untouched.
### Quality-preserving speed design (2026-10-18)

The next speed path keeps `Qwen3-30B-A3B-Q2_K.gguf` as the target model and
keeps its output as the quality authority. It does not replace the target
with the smaller Qwen1.5 model. The llama.cpp server build already exposes
speculative decoding (`--model-draft`): a smaller draft model proposes a few
tokens and the target model verifies them. Accepted tokens still come from
the target distribution, so this is an acceleration mechanism rather than a
quality substitution. The draft model must be small enough to fit beside the
target and KV cache; the current 15 GiB, two-core host is not a suitable
final host for that combined arrangement.

The design has four cooperating parts:

1. **Target authority.** Keep the 30B quantized model responsible for final
   token acceptance and all quality evaluations.
2. **Speculative draft.** Add a small draft model only after a larger-memory
   or GPU-backed host is available; measure acceptance rate and target tokens
   per second against target-only decoding.
3. **Prefix/KV reuse.** Keep the system prompt and unchanged conversation
   prefix in the KV cache so each turn processes only new tokens. This attacks
   time to first token without changing the target model.
4. **Prefill acceleration and admission control.** Use a GPU or a host with
   substantially more CPU cores for long prompt prefill, keep one long request
   active on the current two-core host, and avoid four-way contention that
   reduced decode speed to roughly 1.2--1.8 tokens/sec per request.

The acceptance gate is quality parity on a frozen prompt set: target-only and
speculative runs must produce the same constrained answers and pass the same
structured-output checks. Speed is measured separately as time to first token,
target decode tokens/sec, accepted draft tokens per step, and memory high-water
mark. No speculative or hardware change is production-ready until those
measurements are repeatable.
### Larger target models

The 30B target is the current measured baseline, not a size ceiling. A larger
quality target can use the same architecture: the larger model remains the
verifier and final authority, while a draft model, prefix KV reuse, and
accelerated prefill reduce wasted work. The memory budget must include model
weights, runtime workspace, KV cache, and the draft model together. A 32 GiB
CPU host may fit some larger low-bit targets with a very small active context,
but it leaves little headroom for useful KV cache or speculative decoding; a
64 GiB-or-more host or adequate GPU VRAM is the safer planning envelope. The
actual candidate must be measured from its GGUF size and startup high-water
mark before purchase or deployment.
### Speculative decoding speed probe (2026-10-18)

The existing Qwen1.5-MoE-A2.7B artifact was loaded as a draft beside the
Qwen3-30B target with `--model-draft`, four draft tokens per step, one slot,
and a 256-token context. Both models fit in the isolated process and all
three constrained chat cases stayed correct: arithmetic `1`, the two bullets,
and `7 ** 2`. On this two-core host, however, speculative decoding did not
reduce latency: target-only timings were 7.80, 6.54, and 5.44 seconds for
those cases, while target-plus-draft timings were 16.66, 7.18, and 5.31
seconds. The draft model competed for the same two CPU cores, and the first
case also paid draft startup/prefill overhead.

This rules out speculative decoding as a standalone speed fix on the current
host. It remains a quality-preserving option for a future host where draft and
target work can use separate CPU capacity or GPU acceleration. The immediate
software priorities are persistent prefix KV reuse and faster target prefill;
no production service or binary was changed.
### Prefix KV cache reuse measurement (2026-10-18)

A persistent isolated `llama-server` with `cache_prompt=true` was given a
396-token first turn and then a second turn containing the same conversation
prefix plus a new user request. The first turn took 79.377 seconds. The second
turn took 9.392 seconds and reported 392 cached prompt tokens out of 424.
Both turns returned the expected marker, and the server stopped cleanly without
an assertion. This is the first measured speed improvement that preserves the
30B target: keep one server process alive and retain the unchanged prefix KV
state between turns.

The cache is request-shape sensitive: changing the system prompt or earlier
conversation bytes invalidates the affected suffix. The runtime integration
should therefore keep canonical system text and append new turns rather than
rebuilding equivalent prompts with different serialization. Evidence is
`prefix-cache-20261018T0850Z.json` and `.log` in the isolated data directory.
