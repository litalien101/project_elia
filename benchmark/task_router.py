"""Synthetic checks for TaskFeatureRouter.v1 plus RoutingMap.v1."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.routing_map import VerifiedRoutingMap
from elia.task_router import TaskFeatureRouter


def read_cases():
    return [json.loads(line) for line in Path(__file__).with_name("task_router_cases.jsonl").read_text().splitlines() if line.strip()]


def main():
    cases = read_cases()
    router = TaskFeatureRouter()
    training = [json.loads(line) for line in Path(__file__).with_name("routing_map_cases.jsonl").read_text().splitlines() if line.strip()]
    routes = sorted({route for item in training for route in item["candidates"]} | {"code"})
    route_map = VerifiedRoutingMap(routes)
    for item in training:
        selected = route_map.choose(item["task"], item["candidates"], fallback=item["candidates"][0])
        route_map.observe(item["task"], selected, "success" if selected == item["preferred"] else "failure", verified=True)
    classifier_hits = route_hits = 0
    groups = {}
    before = route_map.snapshot()
    for item in cases:
        predicted = router.classify(item["text"])
        selected = route_map.choose(predicted, ["general", "code"] if item["preferred"] == "code" else
                                    (["general", "math"] if item["preferred"] == "math" else
                                     ["general", "planner"] if item["preferred"] == "planner" else
                                     ["general", "retrieval"]))
        classifier_hits += predicted == item["expected_family"]
        route_hits += selected == item["preferred"]
        group = "known" if item["expected_family"] in {x["task"] for x in training} else "unseen"
        current = groups.setdefault(group, {"count": 0, "classifier": 0, "routes": 0})
        current["count"] += 1
        current["classifier"] += predicted == item["expected_family"]
        current["routes"] += selected == item["preferred"]
    assert before == route_map.snapshot()
    assert len(cases) == 30
    assert classifier_hits >= 25
    report = {
        "suite": "task_router",
        "cases": len(cases),
        "classifier_hits": classifier_hits,
        "classifier_accuracy": classifier_hits / len(cases),
        "route_hits": route_hits,
        "route_accuracy": route_hits / len(cases),
        "groups": {
            key: {**value, "classifier_accuracy": value["classifier"] / value["count"],
                  "route_accuracy": value["routes"] / value["count"]}
            for key, value in sorted(groups.items())
        },
        "map_unchanged": before == route_map.snapshot(),
        "map_stats_after_training": route_map.stats(),
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

