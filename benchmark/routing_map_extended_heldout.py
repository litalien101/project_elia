"""Extended frozen task-family evaluation for RoutingMap.v1."""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.routing_map import VerifiedRoutingMap


def read(name):
    return [json.loads(line) for line in Path(__file__).with_name(name).read_text().splitlines() if line.strip()]


def main():
    training = read("routing_map_cases.jsonl")
    heldout = read("routing_map_extended_heldout.jsonl")
    routes = sorted({route for case in training + heldout for route in case["candidates"]})
    route_map = VerifiedRoutingMap(routes)
    training_tasks = {case["task"] for case in training}
    for case in training:
        selected = route_map.choose(case["task"], case["candidates"], fallback=case["candidates"][0])
        route_map.observe(case["task"], selected,
                          "success" if selected == case["preferred"] else "failure",
                          verified=True, cost=1.0)
    before = route_map.snapshot()
    groups = defaultdict(lambda: {"count": 0, "baseline": 0, "adaptive": 0})
    baseline = adaptive = 0
    for case in heldout:
        group = "known" if case["task"] in training_tasks else "unseen"
        fixed = case["candidates"][0]
        selected = route_map.choose(case["task"], case["candidates"], fallback=fixed)
        fixed_ok = fixed == case["preferred"]
        adaptive_ok = selected == case["preferred"]
        baseline += fixed_ok
        adaptive += adaptive_ok
        groups[group]["count"] += 1
        groups[group]["baseline"] += fixed_ok
        groups[group]["adaptive"] += adaptive_ok
    assert before == route_map.snapshot()
    assert len(heldout) == 60
    report = {
        "suite": "routing_map_extended_heldout",
        "training_cases": len(training),
        "heldout_cases": len(heldout),
        "baseline_successes": baseline,
        "adaptive_successes": adaptive,
        "baseline_accuracy": baseline / len(heldout),
        "adaptive_accuracy": adaptive / len(heldout),
        "groups": {
            key: {
                **value,
                "baseline_accuracy": value["baseline"] / value["count"],
                "adaptive_accuracy": value["adaptive"] / value["count"],
            }
            for key, value in sorted(groups.items())
        },
        "map_unchanged_during_evaluation": before == route_map.snapshot(),
        "map_stats_after_training": route_map.stats(),
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

