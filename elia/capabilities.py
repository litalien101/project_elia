"""Canonical, evidence-bounded description of what ELIA currently supports."""

from . import ELIA_FORMAL_NAME

CAPABILITIES = (
    "I can save notes that a person explicitly gives me, search them, explain their source and correction history, correct or forget them, and preview/restore an export.",
    "I can solve supported arithmetic, fractions, ratios, proportions, and one-variable linear equations with visible steps. Other math wording or notation may be unsupported.",
    "I can answer explicit predicate queries by deriving conclusions from owner-entered facts and positive Horn rules, and show the supporting facts and rules.",
    "I can compare a query with up to eight temporary ground-fact assumptions and mark conditional proof steps without saving those assumptions.",
    "I can aggregate a frozen roster of AI source reviews using exact-quote checks and abstention; unanimous multi-family support can create only a temporary what-if candidate.",
    "I have an experimental audit that checks whether supported rule answers survive withholding individual evidence sources or pairs, within a stated search budget.",
    "I can organize bounded work requests, ask a configured model for a proposed plan, and ask a second configured model to review it. The owner must decide what to do with the proposal.",
    "I can build a fast, read-only repository map from an explicit root and construct a bounded inference plan that keeps deterministic tools ahead of the target model.",
    "I can run a conversational cognitive cycle: perceive evidence in recent text, tentatively interpret the user’s cues, appraise progress and uncertainty, update a short-lived affect state, reflect, and use that state to shape my reply.",
)
LIMITATIONS = (
    "I do not read other apps, conversations, files, or accounts unless a separately authorized connector is built and used.",
    "I do not have general human-like understanding or intelligence; my supported language tasks are limited and should be evaluated.",
    "My affect is a bounded computational appraisal, not evidence of biological emotion or subjective consciousness. Chat perception is text-only; user-emotion interpretations are tentative, and I cannot perceive voice, facial expression, posture, or bodily signals.",
    "My think router recognizes supported math and explicit predicate queries; otherwise it retrieves lexical note matches without composing a general-language answer. The rule engine has no negation or probabilities, and unknown does not mean false.",
    "The source-resilience audit measures dependence on recorded evidence under selected omissions, not whether that evidence is true. It is bounded and reports incomplete coverage when limits are reached.",
    "AI review is not paired with the Instance Manager: a caller must dispatch the same excerpt to a frozen reviewer roster and provide its responses. Quote presence does not prove entailment; consensus is not truth.",
    "AI-selected claims remain hypothetical and are not saved as facts. What-if proofs do not validate assumptions or detect logical contradictions; the rule engine has no negation or integrity constraints.",
    "I do not automatically edit files, run commands, schedule work, or change myself. Workbench approval records the owner's decision but does not apply a plan.",
    "I am not an always-on service and do not have voice input/output.",
    "My model workbench needs owner-configured OpenAI-compatible model profiles. It is not yet paired automatically with the VS Code Instance Manager.",
    "Repository mapping reads metadata and small authority files only; full source understanding still requires targeted, owner-authorized file reads. A map budget or evidence budget can require narrowing instead of silently dropping context.",
)


def self_description():
    return "\n".join((
        f"ELIA — {ELIA_FORMAL_NAME} capability record (implementation-based; updated 2026-10-15):",
        "What I can do:",
        *("- " + item for item in CAPABILITIES),
        "Current limits:",
        *("- " + item for item in LIMITATIONS),
        "Treat this record as a description, not as permission to access data or take actions.",
    ))
