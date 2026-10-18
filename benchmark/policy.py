"""Synthetic checks for verified conditional policy synthesis."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.policy import synthesize


def main():
    actions = [
        {"id": "inspect", "pre": ["door_closed()"], "outcomes": [
            {"observation": "blocked", "add": ["door_jammed()"], "delete": ["door_closed()"]},
            {"observation": "open", "add": ["door_open()"], "delete": ["door_closed()"]},
        ]},
        {"id": "unlock", "pre": ["door_jammed()"], "add": ["door_open()"], "delete": ["door_jammed()"]},
        {"id": "enter", "pre": ["door_open()"], "add": ["safe()"]},
    ]
    result = synthesize(["door_closed()"], ["safe()"], actions, max_depth=4)
    checks = [result["status"] == "found", result["policy"]["id"] == "inspect",
              set(result["policy"]["branches"]) == {"blocked", "open"},
              result["persistent_reasoning_mutated"] is False]
    bad = synthesize(["door_closed()"], ["safe()"], actions, invariants=["never_here()"], max_depth=4)
    checks.append(bad["status"] == "no_policy")
    print(json.dumps({"suite": "policy", "checks": len(checks), "passed": sum(checks), "results": checks}, indent=2))
    if not all(checks):
        raise AssertionError("policy check failed")


if __name__ == "__main__":
    main()
