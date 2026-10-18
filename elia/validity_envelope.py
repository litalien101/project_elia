"""Bounded proof-checked validity envelopes for conditional policies."""
from itertools import combinations
from elia.policy import synthesize
from elia.reasoning import ReasoningError, parse_atom, show_atom

MAX_ASSUMPTIONS = 12
MAX_WORLDS = 4096
MAX_SUPPORTS = 256


def _ground(value):
    return show_atom(parse_atom(value, allow_variables=False))


def _minimal_supports(supports):
    ordered = sorted((frozenset(s) for s in supports), key=lambda s: (len(s), tuple(sorted(s))))
    kept = []
    for candidate in ordered:
        if not any(previous.issubset(candidate) for previous in kept):
            kept.append(candidate)
    return [sorted(s) for s in kept]


def compute(initial_facts, goal_facts, actions, assumptions, invariants=(), max_depth=8,
            max_nodes=2000, max_worlds=MAX_WORLDS, max_supports=MAX_SUPPORTS):
    if not isinstance(assumptions, (list, tuple)):
        raise ReasoningError("envelope assumptions must be a collection")
    atoms = sorted({_ground(value) for value in assumptions})
    if len(atoms) > MAX_ASSUMPTIONS:
        raise ReasoningError("too many envelope assumptions")
    if not isinstance(max_worlds, int) or not 1 <= max_worlds <= MAX_WORLDS:
        raise ReasoningError("max_worlds must be between 1 and {}".format(MAX_WORLDS))
    if not isinstance(max_supports, int) or not 1 <= max_supports <= MAX_SUPPORTS:
        raise ReasoningError("max_supports must be between 1 and {}".format(MAX_SUPPORTS))
    base = {_ground(value) for value in initial_facts}
    assumption_set = set(atoms)
    base -= assumption_set
    worlds = 0
    valid = []
    bounded = False
    # Evaluate worlds from smallest support first, making the result deterministic.
    for size in range(len(atoms) + 1):
        for selected in combinations(atoms, size):
            if worlds >= max_worlds:
                bounded = True
                break
            worlds += 1
            result = synthesize(sorted(base | set(selected)), goal_facts, actions, invariants,
                                max_depth=max_depth, max_nodes=max_nodes)
            if result.get("status") == "found":
                valid.append(frozenset(selected))
        if worlds >= max_worlds:
            bounded = True
            break
    supports = _minimal_supports(valid)
    complete = not bounded and worlds == (1 << len(atoms))
    if len(supports) > max_supports:
        supports = supports[:max_supports]
        bounded = True
    if supports:
        status = "complete" if complete and len(supports) <= max_supports else "partial"
    else:
        status = "no_valid_world" if complete else "bounded_exhausted"
    # For an actual world, the smallest support not contained in it is a conservative breach distance.
    return {"schema": "PolicyEnvelope.v1", "status": status, "assumptions": atoms,
            "supports": supports, "worlds_evaluated": worlds,
            "worlds_total": 1 << len(atoms),
            "complete": complete and not bounded,
            "diagnostics": {"max_worlds": max_worlds, "max_supports": max_supports,
                            "max_depth": max_depth, "max_nodes": max_nodes},
            "persistent_reasoning_mutated": False}


def distance(envelope, present_assumptions):
    """Return a conservative number of additions needed to reach a known support."""
    present = {_ground(value) for value in present_assumptions}
    supports = [set(s) for s in envelope.get("supports", [])]
    if not supports:
        return None
    if any(s.issubset(present) for s in supports):
        return 0
    return min(len(s - present) for s in supports)
