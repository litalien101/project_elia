"""Bounded deterministic expert-residency cache simulator.

This models the control policy around a modular model. It does not load model
weights or perform inference; runtime integration must supply actual tensor
loading and expert IDs.
"""
from collections import OrderedDict


class ExpertCacheError(ValueError):
    """Invalid expert-cache configuration or access."""


class ExpertResidencyCache:
    """LRU cache for bounded expert identifiers."""

    schema = "ExpertResidencyCache.v1"

    def __init__(self, capacity, experts):
        if not isinstance(capacity, int) or capacity < 1 or capacity > 4096:
            raise ExpertCacheError("capacity must be an integer from 1 to 4096")
        if not isinstance(experts, (list, tuple)) or not experts:
            raise ExpertCacheError("experts must be a non-empty list")
        if len(experts) > 4096 or any(not isinstance(x, str) or not x or len(x) > 120 for x in experts):
            raise ExpertCacheError("experts must contain short non-empty IDs")
        if len(set(experts)) != len(experts):
            raise ExpertCacheError("experts must be unique")
        self.capacity = capacity
        self.experts = frozenset(experts)
        self._resident = OrderedDict()
        self._loads = 0
        self._hits = 0
        self._evictions = 0
        self._accesses = 0

    def access(self, task, requested):
        if not isinstance(task, str) or not task or len(task) > 120:
            raise ExpertCacheError("task must be a short non-empty string")
        if not isinstance(requested, (list, tuple)) or not requested or len(requested) > self.capacity:
            raise ExpertCacheError("requested experts must be a non-empty list within capacity")
        if len(set(requested)) != len(requested) or any(x not in self.experts for x in requested):
            raise ExpertCacheError("requested experts must be unique configured IDs")
        hits = misses = 0
        evicted = []
        for expert in requested:
            self._accesses += 1
            if expert in self._resident:
                self._hits += 1
                hits += 1
                self._resident.move_to_end(expert)
                continue
            misses += 1
            self._loads += 1
            if len(self._resident) >= self.capacity:
                old, _ = self._resident.popitem(last=False)
                self._evictions += 1
                evicted.append(old)
            self._resident[expert] = task
        return {"schema": self.schema, "task": task, "requested": list(requested),
                "hits": hits, "misses": misses, "loaded": misses,
                "evicted": evicted, "resident": list(self._resident)}

    def snapshot(self):
        return {"schema": self.schema, "capacity": self.capacity,
                "resident": list(self._resident), "loads": self._loads,
                "hits": self._hits, "evictions": self._evictions,
                "accesses": self._accesses}

    def stats(self):
        return {**self.snapshot(),
                "hit_rate": self._hits / self._accesses if self._accesses else 0.0}
