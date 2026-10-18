# Decisions and open questions

## Decisions

- Project name and visible word spelling: `elia_ai` and `ELIA` — Expert-Layered Inference Architecture.
- Build and maintain ELIA only on the separate Lightsail server at
  `/srv/elia_ai/app`; do not create a local checkout in the companion workspace.
- Do not add a guessed GitHub remote or push. The owner will select the
  repository and publishing workflow explicitly.
- Default to a local deterministic core. A local language model is an optional
  measured adapter, not a prerequisite or a claim of GPU-free LLM parity.
- Preserve original evidence and make derived summaries correctable and
  traceable. Compression must not silently discard source data.
- Treat ASR and TTS as separate components; TTS does not need an LLM.
- Do not rename other apps or fabricate the logo before its exact reference is
  present.

## Inputs still needed

- The exact ELIA reference image/glyph.
- Target operating systems and actual CPU/RAM budget.
- Supported spoken and written languages, voice expectations, and acceptable
  latency.
- Which conversations or apps may be imported, under what consent and
  retention rules, and which users/workspaces must remain isolated.
- Which bounded decisions/actions should be the first success benchmark.
- Backup location, encryption requirements, and recovery expectations.

These are design inputs, not blockers to building the local memory prototype
once the owner selects its first task and target platform.
