"""Three-valued validity-envelope analysis and bounded probe ranking."""
from elia.reasoning import ReasoningError, parse_atom, show_atom

MAX_SUPPORTS = 256
MAX_PROBES = 128


def _ground(v):
    return show_atom(parse_atom(v, allow_variables=False))


def analyze(supports, observations=None, complete=False, max_probes=MAX_PROBES):
    if not isinstance(supports, (list, tuple)):
        raise ReasoningError("supports must be a collection")
    observations = observations or {}
    positive = {_ground(v) for v in observations.get("positive", [])}
    negative = {_ground(v) for v in observations.get("negative", [])}
    if positive & negative:
        raise ReasoningError("observation cannot be both positive and negative")
    normalized = [frozenset(_ground(v) for v in support) for support in supports]
    if len(normalized) > MAX_SUPPORTS:
        raise ReasoningError("too many supports")
    if any(s.issubset(positive) for s in normalized):
        verdict = "in"
    elif complete and normalized and all(s & negative for s in normalized):
        verdict = "out"
    else:
        verdict = "undecided"
    live = [s for s in normalized if not (s & negative)]
    counts = {}
    for support in live:
        for atom in support:
            if atom not in positive and atom not in negative:
                counts[atom] = counts.get(atom, 0) + 1
    probes = sorted(counts, key=lambda atom: (-counts[atom], atom))[:max_probes]
    return {"schema": "EnvelopeObservation.v1", "verdict": verdict,
            "complete": bool(complete), "support_count": len(normalized),
            "live_support_count": len(live), "probes": probes,
            "probe_scores": {atom: counts[atom] for atom in probes},
            "observations": {"positive": sorted(positive), "negative": sorted(negative)},
            "persistent_reasoning_mutated": False}
