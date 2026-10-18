"""Bounded composition checks for independently verified conditional policies."""
from elia.policy import synthesize, _normalize
from elia.reasoning import ReasoningError, parse_atom, show_atom

MAX_POLICIES = 8
MAX_CONFLICTS = 128


def _ground(value):
    return show_atom(parse_atom(value, allow_variables=False))


def _facts(values):
    return frozenset(_ground(v) for v in values)


def _action_map(actions):
    normalized = _normalize(actions)
    return normalized


def compose(policies, max_conflicts=MAX_CONFLICTS):
    if not isinstance(policies, (list, tuple)) or not 1 <= len(policies) <= MAX_POLICIES:
        raise ReasoningError("composition needs 1 to {} policies".format(MAX_POLICIES))
    if not isinstance(max_conflicts, int) or not 1 <= max_conflicts <= MAX_CONFLICTS:
        raise ReasoningError("max_conflicts must be between 1 and {}".format(MAX_CONFLICTS))
    verified = []
    for ordinal, policy in enumerate(policies):
        if not isinstance(policy, dict):
            raise ReasoningError("each policy must be an object")
        actions = policy.get("actions", [])
        result = synthesize(policy.get("initial_facts", []), policy.get("goal_facts", []), actions,
                            policy.get("invariants", []), max_depth=policy.get("max_depth", 8),
                            max_nodes=policy.get("max_nodes", 2000))
        if result.get("status") != "found":
            return {"schema": "PolicyComposition.v1", "status": "unverified_component",
                    "component": ordinal, "component_result": result,
                    "persistent_reasoning_mutated": False}
        verified.append({"id": str(policy.get("id", "policy-{}".format(ordinal))),
                         "initial": _facts(policy.get("initial_facts", [])),
                         "goal": _facts(policy.get("goal_facts", [])),
                         "actions": _action_map(actions), "verification": result})
    conflicts = []
    handoffs = []
    for left_index, left in enumerate(verified):
        for right_index in range(left_index + 1, len(verified)):
            right = verified[right_index]
            if not (left["goal"] & right["initial"] == right["initial"]):
                missing = sorted(right["initial"] - left["goal"])
                conflicts.append({"kind": "handoff_missing", "left": left["id"], "right": right["id"], "facts": missing})
            else:
                handoffs.append({"from": left["id"], "to": right["id"], "facts": sorted(right["initial"])})
            for la in left["actions"]:
                ladd = {atom for o in la["outcomes"] for atom in o["add"]}
                ldel = {atom for o in la["outcomes"] for atom in o["delete"]}
                for ra in right["actions"]:
                    radd = {atom for o in ra["outcomes"] for atom in o["add"]}
                    rdel = {atom for o in ra["outcomes"] for atom in o["delete"]}
                    if (ladd & rdel) or (radd & ldel):
                        conflicts.append({"kind": "effect_interference", "left": left["id"], "right": right["id"],
                                          "left_action": la["id"], "right_action": ra["id"],
                                          "facts": sorted((ladd & rdel) | (radd & ldel))})
                    if len(conflicts) >= max_conflicts:
                        break
                if len(conflicts) >= max_conflicts:
                    break
            if len(conflicts) >= max_conflicts:
                break
        if len(conflicts) >= max_conflicts:
            break
    status = "compatible" if not conflicts else "conflict"
    return {"schema": "PolicyComposition.v1", "status": status,
            "components": [{"id": p["id"], "goal": sorted(p["goal"])} for p in verified],
            "handoffs": handoffs, "conflicts": conflicts,
            "diagnostics": {"component_count": len(verified), "conflict_count": len(conflicts),
                            "max_conflicts": max_conflicts}, "persistent_reasoning_mutated": False}
