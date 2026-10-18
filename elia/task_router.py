"""Bounded lexical task-family feature router for ELIA.

This is a transparent feature layer, not a language model or semantic proof.
It maps short request text to stable task-family IDs for RoutingMap.v1.
"""


class TaskFeatureRouterError(ValueError):
    """Invalid feature-router input."""


DEFAULT_FEATURES = {
    "math": frozenset(("calculate", "calculation", "equation", "fraction", "percentage", "percent", "ratio", "solve", "total")),
    "memory": frozenset(("remember", "memory", "note", "saved", "recall", "preference", "forgot")),
    "planning": frozenset(("plan", "planning", "steps", "schedule", "goal", "organize", "sequence")),
    "grounded": frozenset(("source", "citation", "cite", "evidence", "document", "according", "grounded")),
    "conversation": frozenset(("hello", "explain", "discuss", "help", "question", "tell")),
    "coding": frozenset(("code", "coding", "function", "python", "program", "implement", "script")),
    "safety": frozenset(("safe", "safety", "risk", "permission", "allowed", "dangerous", "harm")),
    "research": frozenset(("research", "compare", "study", "paper", "literature", "investigate")),
    "translation": frozenset(("translate", "translation", "language", "spanish", "french", "german")),
    "debugging": frozenset(("error", "traceback", "failing", "debug", "crash", "exception", "broken")),
}


class TaskFeatureRouter:
    """Classify bounded request text with deterministic token features."""

    schema = "TaskFeatureRouter.v1"

    def __init__(self, features=None, fallback="general"):
        source = features or DEFAULT_FEATURES
        if not isinstance(source, dict) or not source:
            raise TaskFeatureRouterError("features must be a non-empty mapping")
        if not isinstance(fallback, str) or not fallback:
            raise TaskFeatureRouterError("fallback must be a non-empty string")
        normalized = {}
        for family, words in source.items():
            if not isinstance(family, str) or not family or len(family) > 60:
                raise TaskFeatureRouterError("family IDs must be short strings")
            if not isinstance(words, (set, frozenset, list, tuple)) or not words:
                raise TaskFeatureRouterError("each family needs feature words")
            normalized[family] = frozenset(self._token(word) for word in words)
        self.features = {key: normalized[key] for key in sorted(normalized)}
        self.fallback = fallback

    @staticmethod
    def _token(value):
        if not isinstance(value, str):
            raise TaskFeatureRouterError("feature words must be strings")
        token = "".join(char.lower() if char.isalnum() else " " for char in value).strip()
        if not token or " " in token:
            raise TaskFeatureRouterError("feature words must be single tokens")
        return token

    @staticmethod
    def _tokens(text):
        if not isinstance(text, str) or not text or len(text) > 2000:
            raise TaskFeatureRouterError("text must be a bounded non-empty string")
        return frozenset("".join(char.lower() if char.isalnum() else " " for char in text).split())

    def scores(self, text):
        tokens = self._tokens(text)
        return {family: len(tokens.intersection(words))
                for family, words in self.features.items()}

    def classify(self, text):
        scores = self.scores(text)
        best = max(scores.values()) if scores else 0
        if best == 0:
            return self.fallback
        winners = sorted(family for family, score in scores.items() if score == best)
        return winners[0]

    def classify_with_scores(self, text):
        scores = self.scores(text)
        return {"schema": self.schema, "family": self.classify(text),
                "scores": scores, "fallback": self.fallback}

