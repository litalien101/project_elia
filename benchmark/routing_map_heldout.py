"""Frozen held-out evaluation for the verified routing map."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.routing_map import VerifiedRoutingMap


def read_jsonl(name):
    path = Path(__file__).with_name(name)
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main():
    training = read_jsonl("routing_map_cases.jsonl")
    heldout = read_jsonl("routing_map_heldout.jsonl")
    routes = sorted({route for case in training + heldout for route in case["candidates"]})
    route_map = VerifiedRoutingMap(routes)

    for case in training:
        selected = route_map.choose(case["task"], case["candidates"], fallback=case["candidates"][0])
        route_map.observe(case["task"], selected,
                          "success" if selected == case["preferred"] else "failure",
                          verified=True, cost=1.0)

    before = route_map.snapshot()
    baseline = adaptive = 0
    known = unseen = 0
    known_adaptive = known_baseline = 0
    for case in heldout:
        fixed = case["candidates"][0]
        selected = route_map.choose(case["task"], case["candidates"], fallback=fixed)
        fixed_ok = fixed == case["preferred"]
        adaptive_ok = selected == case["preferred"]
        baseline += fixed_ok
        adaptive += adaptive_ok
        if case["task"] in {item["task"] for item in training}:
            known += 1
            known_baseline += fixed_ok
            known_adaptive += adaptive_ok
        else:
            unseen += 1

    after = route_map.snapshot()
    assert before == after
    assert len(heldout) == 12
    report = {
        "suite": "routing_map_heldout",
        "training_cases": len(training),
        "heldout_cases": len(heldout),
        "baseline_successes": baseline,
        "adaptive_successes": adaptive,
        "baseline_accuracy": baseline / len(heldout),
        "adaptive_accuracy": adaptive / len(heldout),
        "known_task_cases": known,
        "known_task_baseline_accuracy": known_baseline / known,
        "known_task_adaptive_accuracy": known_adaptive / known,
        "unseen_task_cases": unseen,
        "map_unchanged_during_evaluation": before == after,
        "map_stats_after_training": route_map.stats(),
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

