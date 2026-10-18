"""Synthetic checks for bounded counterfactual intervention optimization."""
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.intervention import optimize
from elia.reasoning import ReasoningStore


def main():
    store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-intervention-")))
    ep = store.add_source("intervention")
    store.add_rule("open(X) -> ready(X)", "rule", ep)
    before = (len(store.facts()), len(store.rules()), len(store.sources()))
    result = optimize(store, "ready(a)", [
        {"fact": "open(a)", "cost": 4},
        {"fact": "noise(a)", "cost": 1},
    ])
    checks = [result["status"] == "optimal_within_budget",
              result["interventions"][0]["facts"] == ["open(a)"],
              result["interventions"][0]["new_answers"] == ["ready(a)"],
              result["persistent_reasoning_mutated"] is False,
              before == (len(store.facts()), len(store.rules()), len(store.sources()))]
    impossible = optimize(store, "never(a)", ["noise(a)"])
    checks.append(impossible["status"] == "no_feasible_intervention")
    print(json.dumps({"suite": "intervention", "checks": len(checks),
                      "passed": sum(checks), "results": checks}, indent=2))
    if not all(checks):
        raise AssertionError("intervention check failed")


if __name__ == "__main__":
    main()
