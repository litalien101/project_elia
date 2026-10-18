"""Synthetic checks for optional LocalityScheduler.v1 batch integration."""
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.cognitive_loop import CognitiveLoop, CognitiveLoopError
from elia.locality_scheduler import LocalityScheduler, LocalitySchedulerError
from elia.reasoning import ReasoningStore


def main():
    store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-locality-batch-")))
    source = store.add_source("locality-batch")
    store.add_fact("edge(a,b)", "synthetic fact", source)
    store.add_rule("edge(X,Y) -> reach(X,Y)", "synthetic rule", source)
    loop = CognitiveLoop(store=store, locality_scheduler=LocalityScheduler())
    requests = [
        {"id":"memory-1", "kind":"query", "query":"reach(a,Z)", "task_family":"memory"},
        {"id":"math-1", "kind":"query", "query":"reach(a,Z)", "task_family":"math"},
        {"id":"memory-2", "kind":"query", "query":"reach(a,Z)", "task_family":"memory"},
        {"id":"math-2", "kind":"query", "query":"reach(a,Z)", "task_family":"math"},
    ]
    batch = loop.process_batch(requests)
    assert batch["locality"]["scheduler_used"] is True
    assert batch["locality"]["scheduled_order"] == ["memory-1", "memory-2", "math-1", "math-2"]
    assert all(result["result"]["status"] == "proved" for result in batch["results"].values())
    plain = CognitiveLoop(store=store).process_batch(requests)
    assert plain["order"] == ["memory-1", "math-1", "memory-2", "math-2"]
    assert "locality" not in plain
    try:
        loop.process_batch([{"id":"dependent", "kind":"query", "query":"reach(a,Z)",
                             "task_family":"math", "depends_on":[]}])
    except LocalitySchedulerError:
        dependency_guard = True
    else:
        dependency_guard = False
    assert dependency_guard
    print(json.dumps({"suite":"locality_batch_integration", "checks":4, "passed":4,
                      "scheduled_order": batch["locality"]["scheduled_order"],
                      "plain_order": plain["order"],
                      "dependency_guard": dependency_guard}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
