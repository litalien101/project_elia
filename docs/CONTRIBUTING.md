# ELIA — Expert-Layered Inference Architecture contribution workflow

## Project boundary

- Work only in `/srv/elia_ai/app` on the separate Lightsail server. The
  companion workspace must not contain or recreate a local ELIA checkout.
- Read `AGENTS.md`, `README.md`, `ARCHITECTURE.md`, `ROADMAP.md`, and
  `DECISIONS.md` before implementation.
- Source is in `elia/`; `bin/elia` launches it. Private user data belongs only
  in `/srv/elia_ai/data`, outside the source and documentation tree.
- Historical task records may mention the retired local path. Use the current
  handoff and current task note for the authoritative location; do not rewrite
  historical records.

## Safe changes

- Inspect the exact source, callers, backups, permissions, and runtime state
  before changing or replacing files. Preserve unrelated or unexplained data.
- Keep source, docs, generated artifacts, and runtime data distinct. Back up a
  deployed file before replacing it and verify the resulting source hash.
- Never put credentials, private notes, conversations, database files,
  exports, recordings, or model weights in source control or diagnostics.
- Do not connect another application's account, store, queue, or database
  without a specifically scoped owner-approved adapter.
- Keep the deterministic CPU-first implementation as the baseline. Do not add
  inference providers, credentials, models, or dependencies without an
  approved and measured need.
- Require explicit approval for external effects. Keep proposals and outcomes
  inspectable and source-linked.
- Do not add or run tests unless the owner asks to test or verify. Record only
  checks that actually ran and their observed results.

When coordinated from the companion workspace, register and checkpoint the
task in its shared ledger. State the Lightsail host and exact remote paths in
the task context; local ledger claims are cooperative records, not remote file
locks.
