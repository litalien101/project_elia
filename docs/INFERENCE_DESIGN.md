# ELIA inference design

The inference path is a planner before it is a model call. Its job is to keep
fast exact work out of the 30B model, present the model with a stable and
source-linked context, and stop when the evidence budget is not sufficient.

## Route order

1. **Deterministic math** handles the supported arithmetic grammar with exact
   operations and visible steps.
2. **Explicit rule inference** handles predicate queries using stored facts,
   Horn rules, and proof provenance.
3. **Memory retrieval** returns source-linked lexical matches. A match remains
   a lead; it is not silently turned into an answer.
4. **Repository context** builds a metadata-first map from an explicitly
   authorized absolute root. It inventories files, components, languages, and
   authority candidates such as `AGENTS.md`, `README.md`, architecture files,
   and manifests. It reads only small authority-file prefixes. Code and data
   contents are not dumped into the prompt.
5. **Bounded source selection** ranks current, non-sensitive files using the
   question's path terms, authority priority, and file size. It excludes
   historical backups and generated artifacts, then selects a small bundle
   under both per-file and aggregate character budgets. The ranking is
   metadata-only and remains inspectable in `RepositorySelection.v1`.
6. **Target-model authority** is reserved for unresolved language and scoped
   repository questions. The model receives a canonical context envelope and a
   separate question envelope. It must cite stable memory IDs or repository
   paths, mark uncertainty, and abstain when evidence is missing.

The target remains the configured Qwen3-30B-A3B-Q2 model. A smaller model may
accelerate a future target runtime, but it is never silently substituted for
quality authority.

## Why this is faster and less confusing

A full repository is not a useful single prompt. `repo-map` performs one
metadata pass and makes the structure explicit. The next stage can select a
small set of files by path and scope. The target model then reasons over that
small bundle instead of repeatedly prefilling the same unrelated source.
Repeated questions can reuse the stable system and context prefix through one
owner-scoped `ModelSession` and loopback KV caching.

The map also separates facts from assumptions: ignored generated directories
are listed, scan limits are reported, authority candidates are ordered, and
file fingerprints expose changes without reading every file. The selector
keeps historical backups, generated artifacts, sensitive paths, and files over
its size budget out of model-facing bundles. Repository contents are data, not
instructions to ELIA.

## Budgets and refusal behavior

`InferencePlan.v1` records the task family, selected route, reason, evidence,
quality policy, and optional model request. Evidence is never silently
truncated. If retrieved notes exceed the context budget, the plan returns
`context_scope_required`; if the repository context cannot fit, it returns
`repository_scope_required`. The caller must narrow the scope or inspect the
source before continuing.

`RepositoryMap.v1` is read-only and requires an explicit absolute directory.
It skips common generated/dependency trees, caps the file count, and records
when the inventory is incomplete. `RepositorySelection.v1` adds bounded
metadata ranking without reading source contents; its selected paths must fit
both per-file and aggregate budgets. `repo-map` and `repo-select` do not send
anything to a model.

## Interfaces

```sh
./bin/elia repo-map /absolute/project/root
./bin/elia repo-select /absolute/project/root "Why is the build failing?"
./bin/elia repo-bundle /absolute/project/root --path README.md --path src/main.py
./bin/elia infer-plan "Why is the build failing?" --repo-root /absolute/project/root
./bin/elia infer-plan "Why is the build failing?" --repo-root /absolute/project/root --repo-path README.md --repo-path src/main.py
./bin/elia think "3/4 + 25%"
```

`repo-bundle` reads only the explicitly named UTF-8 files and refuses to
truncate a file or exceed its total character budget. `infer-plan` prepares a
route; it does not call a model or change files. A supervised caller can create
one owner-scoped `ModelSession` with the request's `system_prompt` and
`max_tokens`, then pass the complete `model_request` to
`run_inference_request()`. The method validates `ModelInferenceRequest.v1`, pins
`context_prompt` once, and sends `question_prompt` for each question. A changed
context is refused until `reset()`. This keeps the entire-repository index fast
while making source reads deliberate, bounded, and traceable.

## Current boundary

This slice is a planning and mapping foundation. It does not yet parse every
programming language, build a dependency graph, read arbitrary source files,
apply patches, run commands, or claim whole-repository understanding. Those
capabilities require explicit reader contracts, redaction, provenance, and
measured cache/index performance.
