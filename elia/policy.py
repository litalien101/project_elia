"""Bounded verified conditional policy synthesis for finite outcome models."""
from elia.reasoning import ReasoningError, parse_atom, show_atom

MAX_DEPTH = 12
MAX_NODES = 5000
MAX_OUTCOMES = 8


def _ground(text):
    return show_atom(parse_atom(text, allow_variables=False))


def _normalize(actions):
    if not isinstance(actions, (list, tuple)):
        raise ReasoningError("policy actions must be a collection")
    result = []
    for ordinal, action in enumerate(actions):
        if not isinstance(action, dict) or not isinstance(action.get("id"), str) or not action["id"]:
            raise ReasoningError("each policy action needs an id")
        pre = tuple(sorted(_ground(x) for x in action.get("preconditions", action.get("pre", []))))
        base_add = tuple(sorted(_ground(x) for x in action.get("add_effects", action.get("add", []))))
        base_delete = tuple(sorted(_ground(x) for x in action.get("delete_effects", action.get("delete", []))))
        outcomes = action.get("outcomes")
        if outcomes is None:
            outcomes = [{"observation": "default", "add": base_add, "delete": base_delete}]
        if not isinstance(outcomes, (list, tuple)) or not 1 <= len(outcomes) <= MAX_OUTCOMES:
            raise ReasoningError("each action needs 1 to {} outcomes".format(MAX_OUTCOMES))
        normalized_outcomes = []
        seen = set()
        for outcome in outcomes:
            if not isinstance(outcome, dict) or not isinstance(outcome.get("observation"), str):
                raise ReasoningError("each outcome needs an observation")
            observation = outcome["observation"]
            if not observation or observation in seen:
                raise ReasoningError("outcome observations must be unique and non-empty")
            seen.add(observation)
            adds = tuple(sorted(_ground(x) for x in outcome.get("add", base_add)))
            deletes = tuple(sorted(_ground(x) for x in outcome.get("delete", base_delete)))
            normalized_outcomes.append({"observation": observation, "add": adds, "delete": deletes})
        normalized_outcomes.sort(key=lambda item: item["observation"])
        result.append({"id": action["id"], "pre": pre, "outcomes": normalized_outcomes, "ordinal": ordinal})
    return sorted(result, key=lambda item: (item["id"], item["ordinal"]))


def synthesize(initial_facts, goal_facts, actions, invariants=(), max_depth=8, max_nodes=2000):
    if not isinstance(initial_facts, (list, tuple, set)) or not isinstance(goal_facts, (list, tuple, set)):
        raise ReasoningError("policy facts and goals must be collections")
    if not isinstance(max_depth, int) or not 0 <= max_depth <= MAX_DEPTH:
        raise ReasoningError("max_depth must be between 0 and {}".format(MAX_DEPTH))
    if not isinstance(max_nodes, int) or not 1 <= max_nodes <= MAX_NODES:
        raise ReasoningError("max_nodes must be between 1 and {}".format(MAX_NODES))
    state0 = frozenset(_ground(x) for x in initial_facts)
    goals = frozenset(_ground(x) for x in goal_facts)
    invariant_set = frozenset(_ground(x) for x in invariants)
    normalized = _normalize(actions)
    nodes = 0
    branches = 0
    memo = {}
    active = set()
    saw_budget = False

    def search(state, depth):
        nonlocal nodes, branches, saw_budget
        key = (state, depth)
        if key in memo:
            return memo[key]
        if goals.issubset(state):
            return {"status": "found", "policy": {"type": "goal"}}
        if depth >= max_depth:
            saw_budget = True
            return {"status": "bounded_exhausted"}
        if nodes >= max_nodes:
            saw_budget = True
            return {"status": "bounded_exhausted"}
        if not invariant_set.issubset(state) or key in active:
            return {"status": "no_policy"}
        active.add(key)
        nodes += 1
        uncertain = False
        for action in normalized:
            if not set(action["pre"]).issubset(state):
                continue
            child_map = {}
            valid = True
            for outcome in action["outcomes"]:
                branches += 1
                next_state = frozenset((set(state) - set(outcome["delete"])) | set(outcome["add"]))
                child = search(next_state, depth + 1)
                if child["status"] != "found":
                    valid = False
                    uncertain = uncertain or child["status"] == "bounded_exhausted"
                    break
                child_map[outcome["observation"]] = child["policy"]
            if valid:
                result = {"status": "found", "policy": {"type": "action", "id": action["id"], "branches": child_map}}
                active.remove(key)
                memo[key] = result
                return result
        active.remove(key)
        result = {"status": "bounded_exhausted" if uncertain or saw_budget else "no_policy"}
        memo[key] = result
        return result

    result = search(state0, 0)
    return {"schema": "ConditionalPolicy.v1", "status": result["status"],
            "policy": result.get("policy"), "diagnostics": {"nodes": nodes, "branches": branches,
            "max_depth": max_depth, "max_nodes": max_nodes}, "persistent_reasoning_mutated": False}
