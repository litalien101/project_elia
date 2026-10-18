"""Synthetic checks for TaskFeatureRouter.v1 and CognitiveLoop routing."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.cognitive_loop import CognitiveLoop
from elia.reasoning import ReasoningStore
from elia.routing_map import VerifiedRoutingMap
from elia.task_router import TaskFeatureRouter


def main():
    store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-task-route-loop-")))
    source = store.add_source("task-router-integration")
    store.add_fact("edge(a,b)", "synthetic fact", source)
    store.add_rule("edge(X,Y) -> reach(X,Y)", "synthetic rule", source)
    route_map = VerifiedRoutingMap(["adaptive_query", "direct_query"])
    for family in ("math", "memory", "safety"):
        route_map.observe(family, "adaptive_query", "success", verified=True)
        route_map.observe(family, "direct_query", "failure", verified=True)
    loop = CognitiveLoop(store=store, routing_map=route_map,
                         task_router=TaskFeatureRouter())
    cases = [
        ("math", "Calculate the percentage for this invoice."),
        ("memory", "Please recall the note I saved."),
        ("safety", "Is this action safe and allowed?"),
        ("general", "The clouds look unusual."),
    ]
    results = []
    for index, (expected, text) in enumerate(cases, 1):
        response = loop.process({"id": "task-route-{}".format(index),
                                 "kind": "query", "query": "reach(a,Z)",
                                 "text": text})
        assert response["result"]["status"] == "proved"
        assert response["routing"]["task_family"] == expected
        assert response["routing"]["selected"] == "adaptive_query"
        results.append({"expected_family": expected,
                        "family": response["routing"]["task_family"],
                        "selected": response["routing"]["selected"]})
    plain = CognitiveLoop(store=store).process({
        "id": "task-route-plain", "kind": "query", "query": "reach(a,Z)"})
    assert plain["result"]["status"] == "proved"
    assert "task_family" not in plain["routing"]
    print(json.dumps({"suite": "task_router_cognitive_loop", "checks": 5,
                      "passed": 5, "results": results,
                      "plain_routing": plain["routing"]}, indent=2,
                     sort_keys=True))


if __name__ == "__main__":
    main()
