"""Bounded cross-module subgoal certificate reuse for CognitiveCycle.v1."""
import copy
import hashlib
import json
from collections import OrderedDict

MAX_ENTRIES = 512
MAX_NODES = 128
_CACHEABLE = {"proved", "unknown", "found", "no_plan", "no_explanation", "complete", "conditional_proof_found"}


class SubgoalError(ValueError):
    pass


class SubgoalGraph:
    """Share only complete, exact-context results between cognitive cycles."""
    def __init__(self, max_entries=MAX_ENTRIES, max_nodes=MAX_NODES):
        if not isinstance(max_entries, int) or not 1 <= max_entries <= MAX_ENTRIES:
            raise SubgoalError("max_entries out of range")
        if not isinstance(max_nodes, int) or not 1 <= max_nodes <= MAX_NODES:
            raise SubgoalError("max_nodes out of range")
        self.max_entries = max_entries
        self.max_nodes = max_nodes
        self._entries = OrderedDict()
        self._nodes = OrderedDict()
        self._stats = {"hits": 0, "misses": 0, "evictions": 0, "rejected": 0}

    @staticmethod
    def _key(mode, payload, context):
        if not isinstance(mode, str) or not mode:
            raise SubgoalError("mode must be non-empty")
        material = {"mode": mode, "payload": payload, "context": context}
        encoded = json.dumps(material, sort_keys=True, separators=(",", ":"), default=list).encode()
        return hashlib.sha256(encoded).hexdigest()

    def resolve(self, mode, payload, context, resolver):
        key = self._key(mode, payload, context)
        if key in self._entries:
            self._entries.move_to_end(key)
            self._stats["hits"] += 1
            result = copy.deepcopy(self._entries[key])
            if isinstance(result, dict):
                result["subgoal_route"] = "certificate_reuse"
            return result
        self._stats["misses"] += 1
        result = resolver()
        status = result.get("status") if isinstance(result, dict) else None
        complete = status in _CACHEABLE and status not in ("truncated", "limit_reached")
        if not complete:
            self._stats["rejected"] += 1
            return result
        self._entries[key] = copy.deepcopy(result)
        self._entries.move_to_end(key)
        self._nodes[key] = {"mode": mode, "status": status}
        self._nodes.move_to_end(key)
        while len(self._entries) > self.max_entries:
            self._entries.popitem(last=False)
            self._stats["evictions"] += 1
        while len(self._nodes) > self.max_nodes:
            self._nodes.popitem(last=False)
        return result

    def clear(self):
        self._entries.clear()
        self._nodes.clear()

    def snapshot(self):
        return {**self._stats, "entries": len(self._entries), "nodes": len(self._nodes),
                "max_entries": self.max_entries, "max_nodes": self.max_nodes}
