"""Bounded, read-only handoff contract verification for policy composition."""
from elia.reasoning import ReasoningError, parse_atom, show_atom

MAX_FACTS = 256


def _ground(value):
    return show_atom(parse_atom(value, allow_variables=False))


def verify(upstream_guarantees, downstream_requirements, forbidden_facts=(), background_facts=(), complete=True):
    if not isinstance(upstream_guarantees, (list, tuple, set)) or not isinstance(downstream_requirements, (list, tuple, set)):
        raise ReasoningError("handoff guarantees and requirements must be collections")
    if not isinstance(complete, bool):
        raise ReasoningError("complete must be boolean")
    upstream = {_ground(v) for v in upstream_guarantees}
    downstream = {_ground(v) for v in downstream_requirements}
    forbidden = {_ground(v) for v in forbidden_facts}
    background = {_ground(v) for v in background_facts}
    if len(upstream | downstream | forbidden | background) > MAX_FACTS:
        raise ReasoningError("handoff fact bound exceeded")
    missing = sorted(downstream - upstream - background)
    violated = sorted(downstream & forbidden)
    if violated:
        status = "refuted"
    elif missing:
        status = "refuted" if complete else "unknown"
    else:
        status = "verified"
    return {"schema": "HandoffContract.v1", "status": status,
            "required": sorted(downstream), "guaranteed": sorted(upstream | background),
            "missing": missing, "forbidden": violated,
            "complete": complete, "persistent_reasoning_mutated": False}
