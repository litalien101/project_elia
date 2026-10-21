# C3Cloud Agent adapter

ELIA can be used as a custom OpenAI-compatible model in the C3Cloud VS Code
extension. The adapter accepts bounded chat and tool-call requests, then runs
them through ELIA's CognitiveLoop reflection and affect update. Its model ID is
`elia-agent`.

## Data and action boundary

C3Cloud sends the active prompt, recent conversation and relevant saved
memories, the supplied workspace-tool schemas, and only the workspace file
contents or tool results requested during the current coding task to ELIA's
Azure endpoint. It does not upload the whole workspace automatically. ELIA
chooses from the workspace tools supplied by C3Cloud and returns validated
tool-call proposals or a final answer; it has no workspace file
or terminal executor. The C3Cloud extension reads files only from the open
workspace, blocks credential and generated paths, and keeps edit previews and
terminal commands behind its existing VS Code approvals. Tool results are sent
back to ELIA as conversation context so it can decide what to do next.

The selected file content and tool results leave the workstation and are sent
to Azure ELIA for inference. C3Cloud's provider credential is the ELIA web
access token, stored in VS Code SecretStorage by the extension. The endpoint
requires that token for both model discovery and chat. Bearer credentials and
request bodies are not written to ELIA request logs. No upstream provider key
is returned to the extension.

The adapter does not run tests, builds, shell commands, or file operations on
Azure. The user must still approve edits and terminal commands in VS Code.

## Endpoints

- `GET /v1/models` returns the authenticated `elia-agent` model.
- `POST /v1/chat/completions` accepts bounded OpenAI-compatible messages and
  optional function-tool schemas. Streaming and forced tool choice are not
  supported. Both C3Code Chat and Agent modes use non-streaming completions.
  Requests without workspace-tool schemas (Chat mode) route model calls to
  `local-fast` (Qwen3 8B, 2K context); requests carrying workspace-tool schemas
  (Agent mode) route model calls to `local` (Qwen3 30B, 32K context). Tool calls
  are included only when their function names and arguments match a tool
  supplied by C3Cloud. The extension remains responsible for final argument
  validation and all tool execution.

Server-side 503 responses may include an `error.code` from a fixed, safe
allowlist (for example `model_response_invalid_json` or
`model_service_timeout`). The code identifies a failure category only; raw
exception text and request contents are not returned.

If the first Agent reflection is syntactically invalid JSON, ELIA makes one bounded, answer-only recovery generation with no workspace tools. A recovered reply cannot produce a tool call. Valid JSON with an invalid reflection or tool decision still fails closed; if the recovery is also malformed, the safe error category is returned.


The adapter keeps an ephemeral affect state for bearer-authenticated Agent
requests in the ELIA web process. A user turn appraises and updates that state
once; following tool-result rounds preserve it rather than counting the same
user message repeatedly. It resets when the web service restarts. This Agent
state is separate from affect held in browser chat sessions.

## Azure candidate setup and verification (2026-10-19)

The adapter is deployed on the Azure candidate at `https://elia.c3cloud.org/v1`.
The existing setup steps apply:

1. In C3Cloud Settings, select **Custom OpenAI-compatible API**.
2. Set the custom API base URL to `https://elia.c3cloud.org/v1`.
3. Run **C3Cloud: Set Custom API Key** and enter the ELIA Azure runtime access
   token. It is sent as an Authorization bearer token and stored in VS Code
   SecretStorage.
4. Select `elia-agent` from the discovered model list, then use Agent mode for
   workspace coding tasks. Streaming and Chat mode are unsupported.

Candidate checks on 2026-10-19: authenticated `GET /v1/models` returned
`elia-agent`; unauthenticated model and chat-completions requests returned
401 locally, and public unauthenticated model discovery returned 401. A
synthetic ordinary chat returned HTTP 200 in 31.61 seconds. After allowing
bounded tool-only reflections without a prose `reply`, a synthetic
`probe_read_only` function proposal returned HTTP 200 in 44.34 seconds. The
proposal was inspected but not executed. `/health` returned `status=ok` and
`elia-web.service` remained active.

This verifies the local adapter's model and tool-proposal path, not a full
C3Cloud extension round trip, arbitrary workspace tools, or general accuracy.
The model is the configured Azure local 30B profile; observed synthetic
latencies are substantial. Azure runtime files have dated pre-deployment
backups. Lightsail remains the authoritative source and rollback service and
was not restarted. No test suite or build was run.


## Chat and Agent model routing (2026-10-20)

The C3Code extension sends workspace-tool schemas only in Agent mode. Requests
without tools (Chat mode) route every model-backed turn to the existing
`local-fast` Qwen3-8B profile. Short exact greetings may use the existing
fixed-reply path without model inference. Chat compaction retains all
system/developer instructions and the newest conversation messages up to a
6,000-character budget; older context beyond that budget is omitted. The
current user message is not truncated: if it cannot fit with the required
instructions, the request returns `chat_context_too_large` instead of silently
switching to 30B.

Requests with workspace-tool schemas (Agent mode) bypass the quick-reply path
and use the `local` Qwen3-30B profile for model-backed turns, preserving the
full supplied tool schemas and conversation up to the adapter's existing
bounds. There is no automatic cross-tier fallback. Both paths are
non-streaming. This documents source routing only; the live public endpoint has
not been updated or measured for this change.
