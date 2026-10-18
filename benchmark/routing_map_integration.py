"""Synthetic checks for RoutingMap.v1 integration with CognitiveLoop."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.cognitive_loop import CognitiveLoop
from elia.reasoning import ReasoningStore
from elia.routing_map import VerifiedRoutingMap


def main():
    store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-route-loop-")))
    source = store.add_source("routing-integration")
    store.add_fact("edge(a,b)", "synthetic fact", source)
    store.add_rule("edge(X,Y) -> reach(X,Y)", "synthetic rule", source)

    route_map = VerifiedRoutingMap(["adaptive_query", "direct_query"])
    loop = CognitiveLoop(store=store, routing_map=route_map)
    first = loop.process({
        "id": "route-1", "kind": "query", "query": "reach(a,Z)",
        "route_feedback": {"outcome": "success", "verified": True, "cost": 1.0},
    })
    assert first["result"]["status"] == "proved"
    assert first["routing"] == {
        "selected": "adaptive_query",
        "candidates": ["adaptive_query", "direct_query"],
        "map_used": True,
    }

    before = route_map.snapshot()
    second = loop.process({
        "id": "route-2", "kind": "query", "query": "reach(a,Z)",
        "route_feedback": {"outcome": "success", "verified": False, "cost": 1.0},
    })
    assert second["result"]["status"] == "proved"
    assert route_map.snapshot() == before
    checks = ["default adaptive query path and unverified feedback"]

    route_map.observe("query", "direct_query", "success", verified=True, cost=1.0)
    route_map.observe("query", "direct_query", "success", verified=True, cost=1.0)
    route_map.observe("query", "adaptive_query", "failure", verified=True, cost=1.0)
    selected = loop.process({"id": "route-3", "kind": "query", "query": "reach(a,Z)"})
    assert selected["routing"]["selected"] == "direct_query"
    assert selected["result"]["status"] == "proved"
    checks.append("map can select direct query path while preserving proof")

    plain = CognitiveLoop(store=store).process({
        "id": "route-plain", "kind": "query", "query": "reach(a,Z)"})
    assert plain["routing"]["selected"] == "query"
    assert plain["routing"]["map_used"] is False
    assert plain["result"]["status"] == "proved"
    checks.append("default loop behavior remains unchanged")

    print(json.dumps({
        "suite": "routing_map_integration",
        "checks": len(checks),
        "passed": len(checks),
        "results": checks,
        "selected_after_feedback": selected["routing"]["selected"],
        "map_stats": route_map.stats(),
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()

