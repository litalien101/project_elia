"""Synthetic trace benchmark for ExpertResidencyCache.v1."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.expert_cache import ExpertResidencyCache


def run(capacity, trace, experts):
    cache = ExpertResidencyCache(capacity, experts)
    for task, requested in trace:
        cache.access(task, requested)
    return cache.stats()


def main():
    groups = {
        "math": ["math-1", "math-2"],
        "memory": ["memory-1", "memory-2"],
        "safety": ["safety-1", "safety-2"],
        "coding": ["coding-1", "coding-2"],
    }
    experts = [expert for pair in groups.values() for expert in pair]
    interleaved = []
    for _ in range(5):
        for task, pair in groups.items():
            interleaved.extend([(task, pair), (task, pair)])
    grouped = []
    for task, pair in groups.items():
        grouped.extend([(task, pair)] * 10)
    small_interleaved = run(2, interleaved, experts)
    small_grouped = run(2, grouped, experts)
    full_residency = run(8, interleaved, experts)
    assert len(interleaved) == len(grouped) == 40
    assert small_interleaved["capacity"] == small_grouped["capacity"] == 2
    assert small_interleaved["resident"] and len(small_interleaved["resident"]) <= 2
    assert small_interleaved["evictions"] > small_grouped["evictions"]
    assert small_grouped["hit_rate"] > small_interleaved["hit_rate"]
    assert full_residency["evictions"] == 0
    print(json.dumps({"suite": "expert_cache", "checks": 7, "passed": 7,
                      "trace_requests": 40, "small_budget_interleaved": small_interleaved,
                      "small_budget_grouped": small_grouped,
                      "full_residency": full_residency,
                      "interpretation": "task-family locality improves cache reuse under the same resident-expert budget"},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
