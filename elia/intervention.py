"""Bounded, proof-checked counterfactual intervention search."""
import itertools
from elia.reasoning import ReasoningError, parse_atom, show_atom

MAX_CANDIDATES = 32
MAX_CHANGES = 3
MAX_EVALUATIONS = 256


def optimize(store, query, interventions, max_changes=2, top_k=5):
    """Rank explicit hypothetical fact additions without mutating the store."""
    if store is None or not hasattr(store, "ask"):
        raise ReasoningError("intervention optimization requires a reasoning store")
    if not isinstance(interventions, (list, tuple)) or len(interventions) > MAX_CANDIDATES:
        raise ReasoningError("interventions must contain at most {} candidates".format(MAX_CANDIDATES))
    if not isinstance(max_changes, int) or not 1 <= max_changes <= MAX_CHANGES:
        raise ReasoningError("max_changes must be between 1 and {}".format(MAX_CHANGES))
    if not isinstance(top_k, int) or not 1 <= top_k <= 20:
        raise ReasoningError("top_k must be between 1 and 20")
    candidates = []
    seen = set()
    for item in interventions:
        if isinstance(item, str):
            fact, cost = item, 1
        elif isinstance(item, dict):
            fact, cost = item.get("fact"), item.get("cost", 1)
        else:
            raise ReasoningError("each intervention must be a fact or object")
        canonical = show_atom(parse_atom(fact, allow_variables=False))
        if canonical in seen:
            continue
        if not isinstance(cost, (int, float)) or cost < 0 or cost > 1000000:
            raise ReasoningError("intervention costs must be non-negative numbers")
        seen.add(canonical)
        candidates.append((canonical, cost))
    candidates.sort()
    baseline = store.ask(query, rule_scope="relevant")
    baseline_answers = {a.get("conclusion") for a in baseline.get("answers", [])}
    evaluations = []
    evaluated = 0
    exhausted = False
    for size in range(1, min(max_changes, len(candidates)) + 1):
        for combo in itertools.combinations(candidates, size):
            if evaluated >= MAX_EVALUATIONS:
                exhausted = True
                break
            evaluated += 1
            facts = [fact for fact, _ in combo]
            cost = sum(item_cost for _, item_cost in combo)
            report = store.ask(query, hypothetical_facts=facts, rule_scope="relevant")
            answers = {a.get("conclusion") for a in report.get("answers", [])}
            evaluations.append({"facts": facts, "cost": cost,
                                "status": report.get("status"),
                                "search_complete": report.get("search_complete"),
                                "answers": sorted(answers),
                                "new_answers": sorted(answers - baseline_answers)})
        if exhausted:
            break
    successful = [item for item in evaluations if item["status"] == "proved" and item["answers"]]
    successful.sort(key=lambda item: (item["cost"], len(item["facts"]), item["facts"]))
    ranked = successful[:top_k]
    status = "bounded_exhausted" if exhausted else ("optimal_within_budget" if ranked else "no_feasible_intervention")
    return {"schema": "CounterfactualIntervention.v1", "status": status,
            "query": query, "baseline_status": baseline.get("status"),
            "evaluated": evaluated, "candidate_count": len(candidates),
            "max_changes": max_changes, "interventions": ranked,
            "persistent_reasoning_mutated": False}
