"""Synthetic checks for LocalityScheduler.v1 and ExpertResidencyCache.v1."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.expert_cache import ExpertResidencyCache
from elia.locality_scheduler import LocalityScheduler, LocalitySchedulerError


def cache_run(requests):
    expert_map = {family: [family + "-1", family + "-2"]
                  for family in ("math", "memory", "safety", "coding")}
    experts = [expert for pair in expert_map.values() for expert in pair]
    cache = ExpertResidencyCache(2, experts)
    for request in requests:
        cache.access(request["task_family"], expert_map[request["task_family"]])
    return cache.stats()


def main():
    interleaved = []
    families = ("math", "memory", "safety", "coding")
    for _ in range(5):
        for family in families:
            interleaved.extend([{"id": "{}-a".format(family), "task_family": family},
                                {"id": "{}-b".format(family), "task_family": family}])
    scheduled = LocalityScheduler().schedule(interleaved)
    assert len(scheduled) == len(interleaved) == 40
    assert [item["id"] for item in scheduled] != [item["id"] for item in interleaved]
    assert [item["task_family"] for item in scheduled[:10]] == ["math"] * 10
    baseline = cache_run(interleaved)
    improved = cache_run(scheduled)
    assert baseline["hit_rate"] == 0.5
    assert improved["hit_rate"] == 0.9
    assert improved["evictions"] == 6
    assert baseline["evictions"] == 38
    try:
        LocalityScheduler().schedule([{"task_family": "math", "depends_on": []}])
    except LocalitySchedulerError:
        dependency_guard = True
    else:
        dependency_guard = False
    assert dependency_guard
    print(json.dumps({"suite": "locality_scheduler", "checks": 7, "passed": 7,
                      "requests": len(interleaved), "baseline": baseline,
                      "scheduled": improved,
                      "interpretation": "stable family grouping improves cache locality while preserving within-family order"},
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
