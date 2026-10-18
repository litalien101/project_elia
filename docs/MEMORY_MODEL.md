# Memory model

**ELIA means Expert-Layered Inference Architecture.**

Use separately inspectable source and memory records. The first CLI implements
the subset described below in SQLite and does not infer facts from
conversations. Alongside personal notes, the owner may request educational
reference cards in a separate `knowledge.*` scope. Because v1 has no
first-class author/source-type field, each curated card must identify its
preparation status and cite its sources in its text; keep it distinct from
personal memories.

## Source event

```text
SourceEvent
  id
  recorded_at
  origin                 # explicit user note or user correction in v1
  scope                  # personal, project, conversation, etc.
  content                # current prototype stores the explicit note here
  content_sha256
  previous_source_event_id
```

## Assertion

```text
Assertion
  id
  subject / predicate / value
  source_event_ids[]
  asserted_by            # user-confirmed, imported, or system-inferred
  confidence
  valid_from / valid_until
  review_state           # proposed, confirmed, disputed, rejected
  supersedes[]
```

An inference stays a proposal until the user confirms it or an explicitly
approved rule establishes it. Contradictory evidence is retained and shown;
recency can rank it, but should not silently decide truth.

The first runtime does not create inferred assertions. A `memories` row points
to its current `source_event_id`; v1's `review_state` defaults to `user_note`
and does not encode the author of curated reference cards. Personal notes are
owner-supplied. A card prepared by AI at the owner's request must say so in its
content, cite its source material, and use a separate `knowledge.*` scope. No
entry should be presented as independently verified merely because it is
stored. `source_events` store the exact entry, its scope, creation time, event
type, SHA-256 digest, and the previous source event when corrected.
`memory_revisions` links each correction to the evidence it replaced. SQLite
FTS5 indexes current entry text and tags; a search result includes its memory
and source IDs.

Correction changes the current text while preserving the prior source chain.
Forget removes the active memory, revisions, FTS row, and linked source events
from the active database. It cannot remove separately exported JSON or
filesystem/cloud snapshots. Export includes current notes and provenance;
preview validates without writes; restore is accepted only into an empty store.

## Summary and decision

A `Summary` has a version, scope, covered source IDs, compression method,
created time, and validation status. It can be regenerated from retained
evidence. A `DecisionRecord` has a goal, relevant source/assertion IDs, rules
applied, assumptions, proposed action, approval status, tool result, and
outcome source. This makes it possible to answer both “what does ELIA think?”
and “why?”.

## Compaction rules

1. Keep source events immutable by default; edits create a correction or a
   user-approved redaction/deletion operation.
2. Summaries link to all covered source IDs and preserve scope boundaries.
3. Preserve exact values, dates, names, negation, uncertainty, and unresolved
   disagreement. When unsure, keep the source and mark the summary incomplete.
4. Do not treat assistant-generated text as a user fact without provenance and
   confirmation.
5. Re-evaluate retrieval and unsupported-answer rates against held-out cases
   whenever the summary algorithm changes.

## First useful interface

Implemented local CLI verbs: `elia remember`, `elia search`, `elia explain`,
`elia correct`, `elia forget`, `elia export`, and `elia import --preview`.
`elia restore` writes only to an empty store after confirmation. Import preview
shows memory/source counts and does not write anything. No app import adapter
exists yet.
