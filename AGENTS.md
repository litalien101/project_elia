# ELIA — Expert-Layered Inference Architecture contributor notes

ELIA is built and maintained only on the separate Lightsail server. The
project root is `/srv/elia_ai/app` on that server; this workspace must not host
or recreate a local ELIA checkout. Read this file, `README.md`,
`ARCHITECTURE.md`, `ROADMAP.md`, `DECISIONS.md`, and
`docs/CONTRIBUTING.md` before changing the project. Keep the application
local-first and privacy-first; its private runtime data is in the sibling
`/srv/elia_ai/data` directory, outside the project tree.

- Keep original user-approved evidence separate from summaries and inferred
  facts. Derived memory must cite its source record and remain correctable and
  deletable.
- Never place real conversations, transcripts, credentials, tokens, private
  exports, user databases, model weights, or generated personal memory in Git.
  Use synthetic examples only. The root `.gitignore` excludes common local data
  locations and formats.
- Do not ingest or connect another app's store, queue, database, or account
  without a specifically scoped, user-authorized adapter. Do not silently
  switch inference providers or add keys.
- Keep decision rules and tool effects inspectable. Require explicit approval
  for sending messages, changing files, spending money, publishing, or other
  external effects until a narrowly scoped policy is designed and accepted.
- A CPU-first deterministic core is the baseline. Treat local language models,
  embeddings, speech models, and remote services as optional adapters evaluated
  against measured quality, latency, memory use, and privacy.
- Do not claim that compression alone provides general reasoning or that this
  system is conscious. Define measurable task boundaries and evidence.
- Do not rename or rebrand other applications from this repository. Inventory
  each consumer and use its owner project's instructions when a separately
  authorized integration begins.
- Do not add or run tests unless asked to test or verify. When asked, record
  only checks actually run and their observed result.

Keep generated artifacts derived from their authoritative source. When work
is coordinated from the companion development workspace, use its shared task
ledger and identify the remote Lightsail path in every handoff. The ledger is
not part of this project tree, and its historical local ELIA paths do not
authorize rebuilding ELIA on that workspace.

## Companion workspace handoff synchronization

Before starting or finishing ELIA work coordinated from the companion `/srv`
workspace, read `WORKSPACE_HANDOFF.md`. Keep the companion `/srv/ELIA_AGENT.md`
current whenever material ELIA status or next actions change. Treat that path as
the companion machine's file, not a path on this Lightsail host. Follow the
separate-host synchronization and completion requirements in
`WORKSPACE_HANDOFF.md`; never copy secrets or private user data into either
handoff.
