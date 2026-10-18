"""Synthetic comparison of fixed and verified adaptive route selection."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.routing_map import VerifiedRoutingMap


def load_cases():
    path = Path(__file__).with_name("routing_map_cases.jsonl")
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def main():
    cases = load_cases()
    routes = sorted({route for case in cases for route in case["candidates"]})
    adaptive = VerifiedRoutingMap(routes)
    baseline_success = 0
    adaptive_success = 0
    checks = []

    for case in cases:
        candidates = case["candidates"]
        fixed = candidates[0]
        selected = adaptive.choose(case["task"], candidates, fallback=fixed)
        baseline_success += fixed == case["preferred"]
        adaptive_success += selected == case["preferred"]
        adaptive.observe(case["task"], selected,
                         "success" if selected == case["preferred"] else "failure",
                         verified=True, cost=1.0)

    ignored_before = adaptive.snapshot()
    ignored = adaptive.observe("math", "general", "success", verified=False)
    assert ignored["updated"] is False and adaptive.snapshot() == ignored_before
    checks.append("unverified feedback does not update map")

    replay = VerifiedRoutingMap(routes)
    selections = [replay.choose(case["task"], case["candidates"], fallback=case["candidates"][0])
                  for case in cases]
    assert selections == [
        VerifiedRoutingMap(routes).choose(case["task"], case["candidates"], fallback=case["candidates"][0])
        for case in cases
    ]
    checks.append("selection is deterministic before updates")

    snapshot = adaptive.snapshot()
    assert snapshot["schema"] == "RoutingMap.v1"
    assert snapshot["routes"] == routes
    assert adaptive.stats()["trials"] == len(cases)
    checks.append("versioned bounded snapshot and trial accounting")

    report = {
        "suite": "routing_map",
        "cases": len(cases),
        "baseline_successes": baseline_success,
        "adaptive_successes": adaptive_success,
        "baseline_accuracy": baseline_success / len(cases),
        "adaptive_accuracy": adaptive_success / len(cases),
        "checks": len(checks),
        "passed": len(checks),
        "results": checks,
        "map_stats": adaptive.stats(),
        "map": snapshot,
    }
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

