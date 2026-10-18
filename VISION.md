# ELIA — Expert-Layered Inference Architecture vision

## The outcome

ELIA should become a personal assistant that remembers useful, user-approved
information across the user's applications, can explain which evidence shaped
a response or decision, and can carry out routine tasks under clear limits.
The owner wants this to reduce dependence on hosted AI over time and to support
natural voice conversations.

The assistant's "mind" is a practical system of memories, goals, policies,
procedures, and observed outcomes. It is not a claim of consciousness.

## What makes this plausible

A local database, search, explicit decision rules, and a bounded planner can
handle repeatable tasks without a GPU or cloud model. For example, ELIA could
recall a confirmed preference, apply a user's documented rule, propose a next
step, and show its sources. Local text-to-speech does not require an LLM, and
speech recognition is a separate capability that can be benchmarked on CPU.

## The hard boundary

Compression makes information smaller; it does not by itself produce the
abstraction, language generation, or flexible reasoning of a large language
model. Matching broad LLM behavior offline is a research problem, not a promise
of this project. Progress should be measured against a bounded set of real
tasks, with an optional quantized local model tested only if deterministic
retrieval and rules are insufficient.

## Principles

1. **Local by default.** Store personal memory on the user's device. Network
   access is an explicit adapter with visible scope and consent.
2. **Evidence stays addressable.** Summaries and conclusions point to their
   source records; compaction never silently destroys the only copy.
3. **The user can inspect and correct it.** Show why an item was remembered,
   where it came from, how certain it is, and how to edit or forget it.
4. **Separate fact, inference, and plan.** A model or heuristic suggestion is
   not silently promoted to confirmed user knowledge.
5. **Actions have limits.** Explain a proposal and require approval before
   meaningful external effects.
6. **Measure before choosing models.** CPU speed, memory use, language quality,
   speech quality, and retrieval accuracy are benchmark questions.
7. **Use one identity without faking the mark.** The name is `ELIA`. Apply the
   requested exact glyph after the missing reference image is supplied.
\n
## Visual intelligence organism

The owner wants ELIA's visual identity to be an interactive volumetric organism,
not a decorative avatar. At a distance, thousands of small digital particles
resolve into a humanoid woman. Inside the body, the same particles form the
connected systems that make ELIA operate. The woman mesh is a spatial guide;
the visible form is the particle network.

Development proceeds piece by piece. The first complete slice is the head's
ThinkingGraph: attention, questions, approved memories, evidence, hypotheses,
proposed decisions, and safety constraints. Users can zoom from the body into
the head, select a meaningful node, inspect its structured summary and source
links, and open an associated visual artifact. Later slices add memory,
perception, planning, safety, and action regions using the same graph contract.

The visual experience must remain truthful. It may show structured summaries,
evidence relationships, confidence, state changes, simulations, and approved
artifacts. It must not present raw private chain-of-thought as a user feature,
claim consciousness, or show an action as completed before the runtime records
its outcome.
