"""Frozen route-diverse evaluation for TaskFeatureRouter.v1 and RoutingMap.v1."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.routing_map import VerifiedRoutingMap
from elia.task_router import TaskFeatureRouter


def main():
    cases = [json.loads(line) for line in Path(__file__).with_name("task_router_route_diverse.jsonl").read_text().splitlines() if line.strip()]
    assert len(cases) == 40
    preferred = {"math":"adaptive_query", "memory":"adaptive_query", "safety":"adaptive_query", "planning":"adaptive_query", "grounded":"adaptive_query", "conversation":"direct_query", "coding":"direct_query", "research":"direct_query", "translation":"direct_query", "debugging":"direct_query"}
    router = TaskFeatureRouter()
    route_map = VerifiedRoutingMap(["adaptive_query", "direct_query"], exploration=0.35)
    for family, route in sorted(preferred.items()):
        for _ in range(8):
            route_map.observe(family, route, "success", verified=True)
            route_map.observe(family, "direct_query" if route == "adaptive_query" else "adaptive_query", "failure", verified=True)
    before = route_map.snapshot()
    family_hits = route_hits = 0
    rows = []
    for case in cases:
        family = router.classify(case["text"])
        selected = route_map.choose(family, ["adaptive_query", "direct_query"], fallback="adaptive_query")
        family_ok = family == case["family"]
        route_ok = selected == preferred[case["family"]]
        family_hits += family_ok
        route_hits += route_ok
        rows.append({"expected_family": case["family"], "predicted_family": family, "expected_route": preferred[case["family"]], "selected": selected, "family_ok": family_ok, "route_ok": route_ok})
    assert route_map.snapshot() == before
    known_rows = [row for row in rows if row["expected_family"] in {"math", "memory", "safety", "planning", "grounded"}]
    print(json.dumps({"suite":"task_router_route_diverse", "cases":len(cases), "family_accuracy":family_hits/len(cases), "route_accuracy":route_hits/len(cases), "route_correct":route_hits, "family_correct":family_hits, "adaptive_families":len(known_rows), "direct_families":len(cases)-len(known_rows), "map_updated_during_eval":False, "rows":rows}, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
