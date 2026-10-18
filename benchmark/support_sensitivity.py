"""Synthetic checks for proof-support sensitivity."""
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.reasoning import ReasoningStore
from elia.support_sensitivity import analyze


def main():
    store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-support-")))
    first = store.add_source("first")
    second = store.add_source("second")
    store.add_fact("edge(a,b)", "first fact", first)
    store.add_rule("edge(X,Y) -> reach(X,Y)", "first rule", first)
    store.add_fact("edge(a,b)", "second fact", second)
    store.add_rule("edge(X,Y) -> reach(X,Y)", "second rule", second)
    redundant = analyze(store, "reach(a,b)")
    checks = [redundant["status"] == "complete", len(redundant["evaluations"]) == 2,
              all(item["classification"] == "redundant" for item in redundant["evaluations"])]
    critical_store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-support-critical-")))
    only = critical_store.add_source("only")
    critical_store.add_fact("seed(a)", "only fact", only)
    critical_store.add_rule("seed(X) -> unique(X)", "only rule", only)
    critical = analyze(critical_store, "unique(a)")
    checks.extend([critical["status"] == "complete", len(critical["evaluations"]) == 1,
                   critical["evaluations"][0]["classification"] == "critical"])
    print(json.dumps({"suite": "support_sensitivity", "checks": len(checks),
                      "passed": sum(checks), "results": checks}, indent=2))
    if not all(checks):
        raise AssertionError("support sensitivity check failed")


if __name__ == "__main__":
    main()
