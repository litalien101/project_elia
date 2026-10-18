"""Bounded exact dead-end memoization for repeated ELIA searches."""
from collections import OrderedDict
from dataclasses import dataclass

MAX_ENTRIES = 500
MAX_TTL_CYCLES = 50
MAX_STATE_FACTS = 2000


class NogoodError(ValueError):
    pass


@dataclass
class _Entry:
    cycle: int


class NogoodTable:
    """Advisory, in-memory dead-end table with exact-state semantics.

    A hit is valid only for the same namespace and exact canonical state. The
    table never changes facts, rules, or sources, and eviction only loses a
    performance hint; it cannot change an answer.
    """
    def __init__(self, max_entries=MAX_ENTRIES, ttl_cycles=MAX_TTL_CYCLES):
        if not isinstance(max_entries, int) or not 1 <= max_entries <= MAX_ENTRIES:
            raise NogoodError("max_entries out of range")
        if not isinstance(ttl_cycles, int) or not 1 <= ttl_cycles <= MAX_TTL_CYCLES:
            raise NogoodError("ttl_cycles out of range")
        self.max_entries = max_entries
        self.ttl_cycles = ttl_cycles
        self._cycle = 0
        self._entries = OrderedDict()
        self._hits = 0
        self._misses = 0

    @staticmethod
    def _key(namespace, state):
        if not isinstance(namespace, str) or not namespace or len(namespace) > 240:
            raise NogoodError("namespace must be a short non-empty string")
        if not isinstance(state, (set, frozenset, tuple, list)):
            raise NogoodError("state must be a collection")
        values = tuple(sorted(str(item) for item in state))
        if len(values) > MAX_STATE_FACTS:
            raise NogoodError("state exceeds the fact limit")
        return namespace, values

    def begin_cycle(self, namespace=None):
        self._cycle += 1
        cutoff = self._cycle - self.ttl_cycles
        stale = [key for key, entry in self._entries.items() if entry.cycle <= cutoff]
        for key in stale:
            self._entries.pop(key, None)
        return self._cycle

    def contains(self, namespace, state):
        key = self._key(namespace, state)
        entry = self._entries.get(key)
        if entry is None or entry.cycle <= self._cycle - self.ttl_cycles:
            self._misses += 1
            if entry is not None:
                self._entries.pop(key, None)
            return False
        self._entries.move_to_end(key)
        self._hits += 1
        return True

    def record(self, namespace, state):
        key = self._key(namespace, state)
        self._entries.pop(key, None)
        self._entries[key] = _Entry(self._cycle)
        while len(self._entries) > self.max_entries:
            self._entries.popitem(last=False)
        return True

    def contains_shadow(self, namespace, state):
        """Check a caller-projected, provenance-linked dead-end shadow."""
        return self.contains("shadow:" + namespace, state)

    def record_shadow(self, namespace, state):
        """Record a bounded projected dead-end shadow."""
        return self.record("shadow:" + namespace, state)

    def snapshot(self):
        return {"entries": len(self._entries), "hits": self._hits,
                "misses": self._misses, "cycle": self._cycle,
                "max_entries": self.max_entries, "ttl_cycles": self.ttl_cycles}
