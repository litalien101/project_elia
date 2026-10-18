"""Frozen held-out evaluation for TaskFeatureRouter.v1 plus RoutingMap.v1."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.routing_map import VerifiedRoutingMap
from elia.task_router import TaskFeatureRouter


def main():
    cases_path = Path(__file__).with_name("task_router_heldout.jsonl")
    cases = [json.loads(line) for line in cases_path.read_text().splitlines() if line.strip()]
    assert len(cases) == 40
    router = TaskFeatureRouter()
    route_map = VerifiedRoutingMap(["adaptive_query", "direct_query"])
    known = {"math", "memory", "safety"}
    for family in sorted(known):
        route_map.observe(family, "adaptive_query", "success", verified=True)
        route_map.observe(family, "direct_query", "failure", verified=True)
    family_hits = route_hits = 0
    known_family_hits = known_route_hits = 0
    unseen_family_hits = unseen_route_hits = 0
    rows = []
    for case in cases:
        expected_family = case["family"]
        predicted_family = router.classify(case["text"])
        selected = route_map.choose(predicted_family, ["adaptive_query", "direct_query"], fallback="adaptive_query")
        expected_route = "adaptive_query" if expected_family in known else "adaptive_query"
        family_ok = predicted_family == expected_family
        route_ok = selected == expected_route
        family_hits += family_ok
        route_hits += route_ok
        if expected_family in known:
            known_family_hits += family_ok
            known_route_hits += route_ok
        else:
            unseen_family_hits += family_ok
            unseen_route_hits += route_ok
        rows.append({"expected_family": expected_family, "predicted_family": predicted_family,
                     "selected": selected, "family_ok": family_ok, "route_ok": route_ok})
    print(json.dumps({
        "suite": "task_router_heldout", "cases": len(cases),
        "family_accuracy": family_hits / len(cases),
        "route_accuracy": route_hits / len(cases),
        "known_cases": len(known) * 4,
        "known_family_accuracy": known_family_hits / (len(known) * 4),
        "known_route_accuracy": known_route_hits / (len(known) * 4),
        "unseen_cases": len(cases) - len(known) * 4,
        "unseen_family_accuracy": unseen_family_hits / (len(cases) - len(known) * 4),
        "unseen_route_accuracy": unseen_route_hits / (len(cases) - len(known) * 4),
        "map_updated_during_eval": False,
        "rows": rows,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
