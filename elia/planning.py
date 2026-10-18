"""Bounded deterministic planning over ELIA's positive-Horn state model."""
import json
import hashlib
from collections import deque
from elia.reasoning import ReasoningError, parse_atom, parse_rule, show_atom
from elia.nogood import NogoodTable

MAX_DEPTH = 20
MAX_EXPANSIONS = 10000
MAX_ACTIONS = 500
MAX_FACTS = 2000


def _ground_atom(text):
    atom = parse_atom(text, allow_variables=False)
    return show_atom(atom)


def _parse_rule(text):
    body, head = parse_rule(text)
    return body, head


def _unify(pattern, fact, bindings):
    if pattern[0] != fact[0] or len(pattern[1]) != len(fact[1]):
        return None
    result = dict(bindings)
    for wanted, actual in zip(pattern[1], fact[1]):
        if wanted[:1].isupper():
            if wanted in result and result[wanted] != actual:
                return None
            result[wanted] = actual
        elif wanted != actual:
            return None
    return result


def _instantiate(atom, bindings):
    return atom[0], tuple(bindings.get(term, term) for term in atom[1])


def _closure(base_facts, rules):
    known = {parse_atom(item, allow_variables=False) for item in base_facts}
    parsed = list(rules) if all(isinstance(item, tuple) and len(item) == 2 for item in rules) else [_parse_rule(rule) for rule in rules]
    for _ in range(40):
        additions = set()
        for body, head in parsed:
            bindings_list = [{}]
            for pattern in body:
                next_bindings = []
                for bindings in bindings_list:
                    for fact in known:
                        merged = _unify(pattern, fact, bindings)
                        if merged is not None:
                            next_bindings.append(merged)
                bindings_list = next_bindings
                if not bindings_list:
                    break
            additions.update(_instantiate(head, bindings) for bindings in bindings_list)
        fresh = additions - known
        if not fresh:
            return {show_atom(atom) for atom in known}
        known.update(fresh)
        if len(known) > MAX_FACTS:
            raise ReasoningError("planning state exceeds the fact limit")
    raise ReasoningError("planning closure exceeded the round limit")


def _canonical_atom(text, mapping, allow_variables=True):
    atom = parse_atom(text, allow_variables=allow_variables)
    terms = []
    for term in atom[1]:
        if term[:1].isupper():
            terms.append(term)
        else:
            if term not in mapping:
                mapping[term] = "c{}".format(len(mapping))
            terms.append(mapping[term])
    return show_atom((atom[0], tuple(terms)))


def _canonical_problem(base, goals, normalized, rules):
    """Return a symmetry-safe structural form for cache keys and states."""
    mapping = {}
    canonical_base = tuple(sorted(_canonical_atom(item, mapping, False) for item in base))
    canonical_goals = tuple(sorted(_canonical_atom(item, mapping, False) for item in goals))
    canonical_actions = []
    for action in normalized:
        canonical_actions.append({"id": action["id"],
                                  "preconditions": tuple(sorted(_canonical_atom(item, mapping, False) for item in action["preconditions"])),
                                  "add_effects": tuple(sorted(_canonical_atom(item, mapping, False) for item in action["add_effects"])),
                                  "delete_effects": tuple(sorted(_canonical_atom(item, mapping, False) for item in action["delete_effects"])),
                                  "_ordinal": action["_ordinal"]})
    canonical_rules = []
    for rule in rules:
        body, head = parse_rule(rule)
        body_text = tuple(sorted(_canonical_atom(show_atom(item), mapping, True) for item in body))
        head_text = _canonical_atom(show_atom(head), mapping, True)
        canonical_rules.append("{} -> {}".format(" & ".join(body_text), head_text))
    return canonical_base, canonical_goals, tuple(canonical_actions), tuple(canonical_rules), mapping


def _canonical_state(state, mapping):
    return frozenset(_canonical_atom(item, mapping, False) for item in state)


def _normalize_action(action, ordinal):
    if not isinstance(action, dict):
        raise ReasoningError("actions must be objects")
    name = action.get("id", action.get("name"))
    if not isinstance(name, str) or not name or len(name) > 100:
        raise ReasoningError("each action needs a short id or name")
    pre = tuple(sorted(_ground_atom(item) for item in action.get("preconditions", action.get("pre", []))))
    add = tuple(sorted(_ground_atom(item) for item in action.get("add_effects", action.get("add", []))))
    delete = tuple(sorted(_ground_atom(item) for item in action.get("delete_effects", action.get("delete", []))))
    if set(add) & set(delete):
        raise ReasoningError("an action cannot add and delete the same fact")
    return {"id": name, "preconditions": pre, "add_effects": add, "delete_effects": delete, "_ordinal": ordinal}


def _reachable_predicates(base, normalized, rules):
    """Over-approximate predicates producible by facts, actions, and rules."""
    reachable = {parse_atom(item, allow_variables=False)[0] for item in base}
    parsed_rules = [parse_rule(rule) for rule in rules]
    changed = True
    while changed:
        changed = False
        for action in normalized:
            required = {parse_atom(item, allow_variables=False)[0] for item in action["preconditions"]}
            if required.issubset(reachable):
                before = len(reachable)
                reachable.update(parse_atom(item, allow_variables=False)[0] for item in action["add_effects"])
                changed = changed or len(reachable) != before
        for body, head in parsed_rules:
            if {item[0] for item in body}.issubset(reachable):
                if head[0] not in reachable:
                    reachable.add(head[0])
                    changed = True
    return frozenset(reachable)


def _relaxed_reachable_facts(base, normalized, parsed_rules):
    """Compute a delete-relaxed over-approximation of producible ground facts."""
    known = set(base)
    while True:
        closure = _closure(known, parsed_rules)
        additions = set()
        for action in normalized:
            if set(action["preconditions"]).issubset(closure):
                additions.update(action["add_effects"])
        fresh = (set(closure) | additions) - known
        if not fresh:
            return set(closure)
        known.update(fresh)
        if len(known) > MAX_FACTS:
            return None


def _relevant_predicates(goals, normalized, rules):
    """Compute a conservative backward predicate slice for shadow projection."""
    relevant = {parse_atom(item, allow_variables=False)[0] for item in goals}
    changed = True
    while changed:
        changed = False
        for action in normalized:
            add_preds = {parse_atom(item, allow_variables=False)[0] for item in action["add_effects"]}
            if add_preds & relevant:
                before = len(relevant)
                relevant.update(parse_atom(item, allow_variables=False)[0] for item in action["preconditions"])
                changed = changed or len(relevant) != before
        for rule in rules:
            body, head = parse_rule(rule)
            if head[0] in relevant:
                before = len(relevant)
                relevant.update(item[0] for item in body)
                changed = changed or len(relevant) != before
    return frozenset(relevant)


def _shadow_state(state, relevant_predicates):
    """Keep only facts whose predicates can causally reach a goal."""
    return frozenset(item for item in state
                     if parse_atom(item, allow_variables=False)[0] in relevant_predicates)

def _action_priority(action, state, goals, relevant_predicates):
    """Rank applicable actions by bounded goal and causal-frontier progress."""
    added = set(action["add_effects"]) - set(state)
    goal_gain = len(added & set(goals))
    frontier_gain = len({parse_atom(item, allow_variables=False)[0] for item in added} & set(relevant_predicates))
    regress = len(set(action["delete_effects"]) & set(relevant_predicates))
    return (-goal_gain, -frontier_gain, regress, action["id"], action["_ordinal"])


def plan(initial_facts, goal_facts, actions, rules=(), max_depth=8, max_expansions=5000, nogoods=None):
    """Return a bounded, auditable plan without mutating any persistent store.

    Actions are finite, ground STRIPS transitions. Rules are optional positive
    Horn rules used only to derive temporary closure for precondition and goal
    checks. A result of ``limit_reached`` is never reported as ``no_plan``.
    """
    if not isinstance(initial_facts, (list, tuple, set)) or not isinstance(goal_facts, (list, tuple, set)):
        raise ReasoningError("initial_facts and goal_facts must be collections")
    if not isinstance(rules, (list, tuple)):
        raise ReasoningError("rules must be a collection")
    if not isinstance(max_depth, int) or not 0 <= max_depth <= MAX_DEPTH:
        raise ReasoningError("max_depth must be between 0 and {}".format(MAX_DEPTH))
    if not isinstance(max_expansions, int) or not 1 <= max_expansions <= MAX_EXPANSIONS:
        raise ReasoningError("max_expansions must be between 1 and {}".format(MAX_EXPANSIONS))
    base = frozenset(_ground_atom(item) for item in initial_facts)
    goals = frozenset(_ground_atom(item) for item in goal_facts)
    if len(base) > MAX_FACTS:
        raise ReasoningError("initial state exceeds the fact limit")
    normalized = [_normalize_action(action, index) for index, action in enumerate(actions)]
    if len(normalized) > MAX_ACTIONS:
        raise ReasoningError("action set exceeds the action limit")
    normalized.sort(key=lambda action: (action["id"], action["_ordinal"]))
    action_index = {}
    unconditional = []
    for action in normalized:
        if not action["preconditions"]:
            unconditional.append(action)
        for precondition in action["preconditions"]:
            predicate = parse_atom(precondition, allow_variables=False)[0]
            action_index.setdefault(predicate, []).append(action)
    normalized_rules = tuple(rules)
    parsed_rules = tuple(_parse_rule(rule) for rule in normalized_rules)
    reachable_predicates = _reachable_predicates(base, normalized, normalized_rules)
    unreachable_goals = sorted({parse_atom(item, allow_variables=False)[0] for item in goals} - reachable_predicates)
    relaxed_facts = _relaxed_reachable_facts(base, normalized, parsed_rules)
    relaxed_unreachable = sorted(set(goals) - relaxed_facts) if relaxed_facts is not None else []
    if nogoods is not None and not isinstance(nogoods, NogoodTable):
        raise ReasoningError("nogoods must be a NogoodTable")
    canonical_base, canonical_goals, canonical_actions, canonical_rules, mapping = _canonical_problem(
        base, goals, normalized, normalized_rules)
    signature = json.dumps({"base": canonical_base, "goals": canonical_goals,
                            "actions": canonical_actions, "rules": canonical_rules,
                             "max_depth": max_depth},
                           sort_keys=True, default=list).encode("utf-8")
    namespace = "plan-skeleton:" + hashlib.sha256(signature).hexdigest()
    relevant_predicates = _relevant_predicates(goals, normalized, normalized_rules)
    if nogoods is not None:
        nogoods.begin_cycle(namespace)
    if unreachable_goals or relaxed_unreachable:
        nogood_hits = 0
        if nogoods is not None and nogoods.contains(namespace, _canonical_state(base, mapping)):
            nogood_hits = 1
        elif nogoods is not None:
            nogoods.record(namespace, _canonical_state(base, mapping))
        reason = "unreachable_goal_predicate" if unreachable_goals else "relaxed_goal_fact_unreachable"
        return {"status": "no_plan", "actions": [], "state_trace": [], "goal_facts": sorted(goals),
                "diagnostics": {"expanded_nodes": 0, "generated_actions": 0, "nogood_hits": nogood_hits,
                                "candidate_scans": 0, "pruned_reason": reason,
                                "unreachable_predicates": unreachable_goals,
                                "unreachable_facts": relaxed_unreachable}}
    queue = deque([(base, tuple(), (base,))])
    visited = {tuple(sorted(base))}
    expanded = 0
    generated = 0
    hit_depth_limit = False
    nogood_hits = 0
    candidate_scans = 0
    while queue:
        state, action_trace, state_trace = queue.popleft()
        if nogoods is not None and nogoods.contains(namespace, _canonical_state(state, mapping)):
            nogood_hits += 1
            continue
        if nogoods is not None and nogoods.contains_shadow(
                namespace, _canonical_state(_shadow_state(state, relevant_predicates), mapping)):
            nogood_hits += 1
            continue
        closure = _closure(state, parsed_rules)
        if goals.issubset(closure):
            return {"status": "found", "actions": list(action_trace), "state_trace": [list(sorted(item)) for item in state_trace],
                    "goal_facts": sorted(goals), "diagnostics": {"expanded_nodes": expanded, "generated_actions": generated, "nogood_hits": nogood_hits, "candidate_scans": candidate_scans}}
        if len(action_trace) >= max_depth:
            hit_depth_limit = True
            if nogoods is not None:
                nogoods.record(namespace, _canonical_state(state, mapping))
            continue
        expanded += 1
        if expanded > max_expansions:
            return {"status": "limit_reached", "actions": [], "state_trace": [], "goal_facts": sorted(goals),
                    "diagnostics": {"expanded_nodes": expanded - 1, "generated_actions": generated, "nogood_hits": nogood_hits, "candidate_scans": candidate_scans}}
        applicable = False
        candidate_map = {action["_ordinal"]: action for action in unconditional}
        for fact in closure:
            predicate = parse_atom(fact, allow_variables=False)[0]
            for action in action_index.get(predicate, ()):
                candidate_map[action["_ordinal"]] = action
        candidates = [action for action in candidate_map.values()
                      if set(action["preconditions"]).issubset(closure)]
        candidate_scans += len(candidate_map)
        candidates.sort(key=lambda action: _action_priority(
            action, state, goals, relevant_predicates))
        for action in candidates:
            applicable = True
            generated += 1
            next_state = frozenset((set(state) - set(action["delete_effects"])) | set(action["add_effects"]))
            if len(next_state) > MAX_FACTS:
                continue
            key = tuple(sorted(next_state))
            if key in visited:
                continue
            visited.add(key)
            step = {"id": action["id"], "preconditions": list(action["preconditions"]), "add_effects": list(action["add_effects"]), "delete_effects": list(action["delete_effects"])}
            queue.append((next_state, action_trace + (step,), state_trace + (next_state,)))
        if not applicable and nogoods is not None:
            canonical_state = _canonical_state(state, mapping)
            nogoods.record(namespace, canonical_state)
            nogoods.record_shadow(namespace, _canonical_state(
                _shadow_state(state, relevant_predicates), mapping))
    status = "limit_reached" if hit_depth_limit else "no_plan"
    return {"status": status, "actions": [], "state_trace": [], "goal_facts": sorted(goals),
            "diagnostics": {"expanded_nodes": expanded, "generated_actions": generated, "nogood_hits": nogood_hits, "candidate_scans": candidate_scans}}
