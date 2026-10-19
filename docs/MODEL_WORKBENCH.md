# Supervised model workbench

The ELIA (Expert-Layered Inference Architecture) workbench lets ELIA send a bounded owner-written work request to one model for a plan and a second model for an independent review. It stores proposals and reviews in a separate owner-only `workbench.sqlite3` under ELIA private data. It never reads project files, edits files, runs commands, or applies an approved proposal. “Approve” records the owner's decision only.

## Configure model profiles

This version calls OpenAI-compatible HTTPS `/chat/completions` endpoints. A loopback HTTP endpoint is allowed for a local gateway. For loopback llama-server endpoints, ELIA sends `cache_prompt=true` and uses stable message serialization so a persistent server can reuse unchanged conversation-prefix KV state; external provider requests do not receive this llama.cpp-specific field. The configuration contains endpoint/model names and environment variable *names*, never API keys. Create `~/.config/elia/model-profiles.json` with mode `0600`:

```json
{
  "profiles": {
    "planner": {"endpoint": "https://provider.example/v1/chat/completions", "model": "configured-model-id", "api_key_env": "ELIA_PLANNER_TOKEN"},
    "reviewer": {"endpoint": "https://another-provider.example/v1/chat/completions", "model": "another-configured-model-id", "api_key_env": "ELIA_REVIEWER_TOKEN"}
  }
}
```

Set named credential environment variables in ELIA's protected launch environment. Never put their values in this JSON file, ELIA data, shell history, or task notes. These generic profiles are not automatically discovered from the VS Code Instance Manager. A manager-issued gateway connection still needs an authorized endpoint and client credential made available to ELIA through a separately reviewed secure configuration path. ELIA does not bundle provider keys or tokens.

## Capability awareness

Run `./bin/elia about` to see ELIA's current implementation-based capability record. The planner and reviewer receive this same record, including the facts that ELIA has no file executor, general intelligence claim, background service, or automatic Instance Manager pairing. This helps models make plans that fit the actual system; it does not give ELIA human-like self-awareness. Keep `elia/capabilities.py` aligned with code changes.

## Use

```sh
./bin/elia work create --kind review --goal "Review the bounded math benchmark" --scope "benchmark/" --context "Check clarity and edge cases only."
./bin/elia work providers
./bin/elia work list
./bin/elia work show WORK_ITEM_UUID
./bin/elia work plan WORK_ITEM_UUID --planner planner --reviewer reviewer --send-to-models
./bin/elia work approve WORK_ITEM_UUID --note "Reviewed the proposal"
./bin/elia work reject WORK_ITEM_UUID --note "Out of scope"
```

`--send-to-models` confirms that the goal, scope, context, and planner proposal will be sent to the two endpoints. Use only non-sensitive task material. Model output is untrusted data and must match bounded JSON before storage. A reviewer may recommend changes; ELIA does not resolve disagreement or learn from model output automatically. The planner returns a summary, 1–8 steps, checks, and risks. The reviewer returns approve/revise, concerns, and missing checks. Neither model can call ELIA tools. Calls have a 60-second timeout and 1 MB response cap. ELIA validates planner and reviewer JSON locally; a format failure gets one bounded correction retry, and a second failure is rejected without saving the work item.

This optional API workbench is separate from offline `elia think`. `elia think` uses only local math, rules, and memory retrieval. The API workbench is a supervised planning loop, not autonomous self-maintenance or self-learning. File inventories, code changes, automatic scheduling, Instance Manager discovery, and outcome-based learning are not implemented.

## Inference planner and repository map

The separate `InferencePlan.v1` path plans a route before a model call. Exact math and explicit rule queries stay local; lexical memory stays source-linked; unresolved language uses the configured target model. `./bin/elia repo-map /absolute/root` performs a fast metadata-only inventory and reads only small authority-file prefixes. `./bin/elia repo-bundle /absolute/root --path README.md --path src/main.py` reads an explicitly selected UTF-8 source bundle. `./bin/elia infer-plan QUESTION --repo-root /absolute/root --repo-path README.md --repo-path src/main.py` adds the map and selected files to a bounded, canonical model context.

The plan keeps the context envelope separate from the question envelope so one persistent owner-scoped `ModelSession` can prime a repository context once and reuse it. Evidence is never silently truncated. An oversized memory bundle returns `context_scope_required`, and an oversized repository context returns `repository_scope_required`. The map is an index for targeted reads, not a claim that ELIA has understood every source file. See `docs/INFERENCE_DESIGN.md`.

## Persistent local session contract (research runtime)

For the 30B local target, use one explicit `ModelSession` per owner and
conversation. The session keeps a stable system message followed by completed
user and assistant turns, and sends the full ordered message list with
`cache_prompt=true` to a loopback llama-server. When the server stays alive,
llama.cpp can reuse the unchanged prefix KV state on the next turn instead of
prefilling it again.

A session is created from a configured profile and is not shared between users
or requests. `ask()` appends a user turn only after the request succeeds, so a
failed request can be retried without changing the prefix. `run_inference_request()`
accepts the planner's `ModelInferenceRequest.v1`, verifies that its system prompt
and cache strategy match the session, adds its context envelope as one stable
user message, and sends only the question to the endpoint. Reusing the same
context returns `context_primed: false`; changing it requires `reset()` so
repository scopes cannot be mixed in one cached session. `reset()` retains the
base system message and discards prior turns and context. The session rejects
oversized messages, histories, and turn counts instead of silently truncating
context. Changing any earlier message bytes, model, template, or sampling
settings can invalidate the server cache; the client therefore keeps message
order and JSON serialization stable.

This client contract assumes a separately supervised, long-lived local
llama-server process. It does not start, stop, or restart a server from a user
request, and it does not change `elia-web.service`. Server lifecycle, model
loading, memory limits, health checks, and recovery belong to the isolated
runtime deployment that will be measured before any production integration.

## Isolated resident-server launcher

The research tree includes `bin/elia-local-model-server`, an owner-supervised
foreground launcher for the 30B target. It requires explicit absolute paths to
the `llama-server` executable and GGUF file, binds only to a loopback IP, and
validates context, thread, batch, parallel-slot, cache, and startup limits. It
waits for `/health`, prints a `READY` line, and forwards shutdown so the model
process exits cleanly. The server is never daemonized or started by a request.

Example on the isolated host:

```sh
./bin/elia-local-model-server \\
  --server /srv/elia_ai/data/.elia-weight-residency-20261017/llama-build-cpu-paged-static/bin/llama-server \\
  --model /srv/elia_ai/data/.elia-weight-residency-20261017/Qwen3-30B-A3B-Q2_K.gguf \\
  --context 2048 --threads 2 --batch 512 --ubatch 128 --parallel 1 \\
  --moe-cache-mib 0 --port 19997
```

This command is for isolated measurement only. It does not alter
`elia-web.service`; a separate supervisor or terminal owns its lifecycle.

The measured research default is batch 512 with physical batch 128: on the
two-core host this preserved exact synthetic output and reduced a 657-token
prefill from 102.612 seconds at batch 128/ubatch 32 to 79.446 seconds. Keep
these values subject to the host memory check; lowering them remains an
explicit fallback if a different context or model does not fit.

The launcher also exposes `--no-cont-batching` and `--poll-batch {0,1}` as
opt-in scheduling probes. On the current two-core host they did not improve a
short exact request: baseline was 5.719/5.697 seconds for two turns, while the
probe was 5.738/5.693 seconds. Both returned the exact marker and reused 27
cached tokens. These flags remain diagnostic options for future hardware and
are not the default.

The launcher exposes `--flash-attn {auto,on,off}` for explicit runtime probes.
On the current CPU host, `auto` took 5.739/5.722 seconds for two short turns;
forcing `on` took 5.771/5.731 seconds. Both answers were exact and reused 27
cached tokens, so `auto` remains the default. Flash Attention should be
retested only when the runtime has a suitable accelerator.


## Current two-vCPU host result

Keep the resident launcher at two inference threads, batch 512, physical batch
128, one slot, zero MoE cache, and Flash Attention `auto`. A short isolated
probe measured 6.670/3.900 seconds with one thread versus 5.705/3.239 seconds
with two threads while preserving the first marker. A native AVX-512 build was
rejected after aborting during model load; the known-good AVX2 build remains the
runtime. These host-specific results are recorded in `WORKSPACE_HANDOFF.md`.

## Tiered local model profiles

A supervised host may expose three owner-only loopback profiles: `local-fast`
for Qwen3-8B on short, low-risk conversational or translation work,
`local-balanced` for Qwen3-14B general synthesis, and `local` for Qwen3-30B
quality-sensitive grounded, coding, research, planning, and review work. The deterministic math, proof, and source-linked memory
routes remain ahead of both profiles. ELIA does not switch the default
automatically until a matched held-out quality and latency comparison supports
that policy; callers choose the profile explicitly through the protected model
profile configuration.
