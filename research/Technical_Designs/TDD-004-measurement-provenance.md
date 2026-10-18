# TDD-004 — Measurement and Provenance

**Status:** design; partially implemented through isolated logs and handoffs.

Every report must link model identity, source/binary hashes, command line,
hardware, kernel, dataset hash, seed, raw logs, derived metrics, and decision.
Derived numbers must be recomputable from retained raw output. Corrections add a
new record and never erase the earlier observation.
