# ELIA-EXP-003 — Callback State and Determinism

**Status:** completed diagnostic; partial explanation only.

## Question

Do shared callback scratch buffers or reentrant cache callbacks cause the
nondeterministic C1 output?

## Method and result

The exact cache invocation was repeated with two diagnostics:

- A process-local mutex around the cache callback produced `Paris` twice.
- Moving `ids` and `fills` scratch vectors from shared implementation state to
  callback-local state produced `Paris` twice.
- Unguarded exact-baseline runs produced `Paris` and then `a`.

Serialization and callback-local scratch state remove a source of nondeterminism,
but both deterministic diagnostics remain divergent from C0 (`a`). They are not
correctness fixes.

## Disposition

Shared callback state is a plausible contributor to nondeterminism, not the
complete semantic explanation. Diagnostics were removed immediately after the
runs. Earlier shortened invocations without cache activation flags are marked
non-evidence in the lab notebook and must not be reused.
