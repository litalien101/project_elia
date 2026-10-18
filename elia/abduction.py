"""Bounded abductive diagnosis over ELIA's temporary what-if proofs."""
import itertools
import json
from elia.reasoning import MAX_HYPOTHETICAL_FACTS, ReasoningError, parse_atom, show_atom

MAX_HYPOTHESES = MAX_HYPOTHETICAL_FACTS
MAX_CANDIDATES = 1000
MAX_RESULTS = 20


def _ground(text):
    return show_atom(parse_atom(text, allow_variables=False))


def _normalize_assumables(assumables):
    if not isinstance(assumables, (list, tuple)):
        raise ReasoningError("assumables must be a list")
    result = []
    seen = set()
    for item in assumables:
        if isinstance(item, str):
            atom, cost = item, 1
        elif isinstance(item, dict):
            atom, cost = item.get("atom"), item.get("cost", 1)
        else:
            raise ReasoningError("each assumable must be an atom or object")
        canonical = _ground(atom)
        if canonical in seen:
            raise ReasoningError("duplicate assumable: {}".format(canonical))
        if not isinstance(cost, (int, float)) or isinstance(cost, bool) or cost <= 0:
            raise ReasoningError("assumable costs must be positive numbers")
        seen.add(canonical)
        result.append((canonical, float(cost)))
    return sorted(result, key=lambda item: (item[1], item[0]))


def _constraints_hold(store, constraints, assumptions):
    for constraint in constraints:
        if not isinstance(constraint, (list, tuple)) or not constraint:
            raise ReasoningError("constraints must be non-empty atom lists")
        if all(store.ask(_ground(atom), max_answers=1, hypothetical_facts=list(assumptions))["status"] == "proved"
               for atom in constraint):
            return False
    return True


def diagnose(store, query, assumables, constraints=(), max_hypotheses=4,
             max_cost=100, max_candidates=1000, max_results=20):
    """Find minimal declared temporary assumptions that prove a ground query.

    Results are candidates, not truths. Persistent facts, rules, and sources are
    never changed. ``truncated`` means the search bound prevented completeness.
    """
    query = _ground(query)
    if not isinstance(max_hypotheses, int) or not 0 <= max_hypotheses <= MAX_HYPOTHESES:
        raise ReasoningError("max_hypotheses must be between 0 and {}".format(MAX_HYPOTHESES))
    if not isinstance(max_cost, (int, float)) or max_cost < 0:
        raise ReasoningError("max_cost must be non-negative")
    if not isinstance(max_candidates, int) or not 1 <= max_candidates <= MAX_CANDIDATES:
        raise ReasoningError("max_candidates must be between 1 and {}".format(MAX_CANDIDATES))
    if not isinstance(max_results, int) or not 1 <= max_results <= MAX_RESULTS:
        raise ReasoningError("max_results must be between 1 and {}".format(MAX_RESULTS))
    entries = _normalize_assumables(assumables)
    if len(entries) > MAX_HYPOTHESES * max_candidates:
        entries = entries[:MAX_HYPOTHESES * max_candidates]
    before = (len(store.facts()), len(store.rules()), len(store.sources()))
    baseline = store.ask(query, max_answers=1)
    candidates = []
    accepted_sets = []
    evaluated = 0
    truncated = False

    combos = []
    for size in range(0, min(max_hypotheses, len(entries)) + 1):
        for subset in itertools.combinations(entries, size):
            atoms = tuple(sorted(item[0] for item in subset))
            cost = sum(item[1] for item in subset)
            if cost <= max_cost:
                combos.append((cost, size, atoms, subset))
    combos.sort(key=lambda item: (item[0], item[1], item[2]))
    if len(combos) > max_candidates:
        combos = combos[:max_candidates]
        truncated = True

    for cost, size, atoms, subset in combos:
        evaluated += 1
        if any(existing < set(atoms) for existing in accepted_sets):
            continue
        if not _constraints_hold(store, constraints, atoms):
            continue
        report = store.ask(query, max_answers=1, hypothetical_facts=list(atoms))
        if report["status"] != "proved" or not report["answers"]:
            continue
        answer = report["answers"][0]
        uses_hypothesis = store._proof_uses_hypothesis(answer["proof"])
        if atoms and not uses_hypothesis:
            continue
        if not atoms and baseline["status"] != "proved":
            continue
        accepted_sets.append(set(atoms))
        candidates.append({"assumptions": list(atoms), "cost": cost,
                           "conclusion": answer["conclusion"], "proof": answer["proof"]})
        if len(candidates) >= max_results:
            truncated = len(combos) > evaluated
            break

    after = (len(store.facts()), len(store.rules()), len(store.sources()))
    candidates.sort(key=lambda item: (item["cost"], tuple(item["assumptions"]), item["conclusion"]))
    if candidates:
        status = "truncated" if truncated else "complete"
    else:
        status = "truncated" if truncated else "no_explanation"
    return {"query": query, "status": status, "diagnoses": candidates,
            "baseline_status": baseline["status"], "evaluated_candidates": evaluated,
            "persistent_knowledge_changed": before != after,
            "limits": {"max_hypotheses": max_hypotheses, "max_cost": max_cost,
                       "max_candidates": max_candidates, "max_results": max_results},
            "interpretation": ("These are minimal declared assumptions that yield a temporary proof; they are not established causes."
                               if candidates else "No declared assumption set yielded a proof within the configured bounds.")}
