"""Certificate-guarded proof reuse for repeated ELIA queries.

The cache changes execution order only. It reuses results solely for an exact
fact/rule snapshot and validates every stored proof certificate before return.
"""
import copy
import hashlib
import json
from collections import OrderedDict

from elia.reasoning import ReasoningError, parse_atom, parse_rule, show_atom

MAX_ENTRIES = 2048
MAX_CERTIFICATE_NODES = 100


def _unify(pattern, ground, bindings):
    if pattern[0] != ground[0] or len(pattern[1]) != len(ground[1]):
        return None
    result = dict(bindings)
    for wanted, actual in zip(pattern[1], ground[1]):
        if wanted[:1].isupper():
            if wanted in result and result[wanted] != actual:
                return None
            result[wanted] = actual
        elif wanted != actual:
            return None
    return result


class VerifiedProofCache:
    """Bounded exact-snapshot cache around a ReasoningStore."""
    def __init__(self, store, max_entries=MAX_ENTRIES):
        if not isinstance(max_entries, int) or not 1 <= max_entries <= MAX_ENTRIES:
            raise ReasoningError("cache entries must be between 1 and {}".format(MAX_ENTRIES))
        self.store = store
        self.max_entries = max_entries
        self._entries = OrderedDict()
        self._stats = {"hits": 0, "misses": 0, "validations": 0, "invalid_certificates": 0, "evictions": 0}

    def _snapshot(self):
        facts = [dict(row) for row in self.store.facts()]
        rules = [dict(row) for row in self.store.rules()]
        material = {
            "facts": sorted((row["id"], row["atom"], row["source"], row["episode_id"]) for row in facts),
            "rules": sorted((row["id"], row["rule_text"], row["source"], row["episode_id"]) for row in rules),
        }
        token = hashlib.sha256(json.dumps(material, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        return token, {row["id"]: row for row in facts}, {row["id"]: row for row in rules}

    @staticmethod
    def _proof_valid(proof, facts, rules, depth=0):
        if depth > MAX_CERTIFICATE_NODES or not isinstance(proof, dict):
            return False
        kind = proof.get("type")
        try:
            statement = parse_atom(proof.get("statement"), allow_variables=False)
        except Exception:
            return False
        if kind == "fact":
            evidence = proof.get("evidence")
            if not isinstance(evidence, list) or not evidence:
                return False
            return all((item.get("id") in facts and facts[item["id"]]["atom"] == show_atom(statement)
                        and facts[item["id"]]["episode_id"] == item.get("episode_id")
                        and facts[item["id"]]["source"] == item.get("source")) for item in evidence)
        if kind != "inference" or proof.get("id") not in rules:
            return False
        row = rules[proof["id"]]
        if (row["rule_text"] != proof.get("rule") or row["source"] != proof.get("source")
                or row["episode_id"] != proof.get("episode_id")):
            return False
        try:
            body, head = parse_rule(row["rule_text"])
            children = proof.get("because")
            if not isinstance(children, list) or len(children) != len(body):
                return False
            bindings = {}
            for pattern, child in zip(body, children):
                child_atom = parse_atom(child.get("statement"), allow_variables=False)
                bindings = _unify(pattern, child_atom, bindings)
                if bindings is None or not VerifiedProofCache._proof_valid(child, facts, rules, depth + 1):
                    return False
            return _unify(head, statement, bindings) is not None
        except Exception:
            return False

    @classmethod
    def _report_valid(cls, query, report, facts, rules):
        try:
            query_atom = parse_atom(query)
        except Exception:
            return False
        if report.get("status") not in ("proved", "unknown") or not report.get("search_complete"):
            return False
        for answer in report.get("answers", []):
            conclusion = parse_atom(answer.get("conclusion"), allow_variables=False)
            bindings = _unify(query_atom, conclusion, {})
            if bindings is None or bindings != answer.get("bindings"):
                return False
            if not cls._proof_valid(answer.get("proof"), facts, rules):
                return False
        return True

    def ask(self, query, max_answers=20, hypothetical_facts=None,
            withheld_episode_ids=None, diagnostics=False):
        bypass = bool(hypothetical_facts or withheld_episode_ids or diagnostics)
        snapshot, facts, rules = self._snapshot()
        key = (snapshot, query, max_answers)
        if not bypass and key in self._entries:
            cached = self._entries.pop(key)
            self._stats["validations"] += 1
            if self._report_valid(query, cached, facts, rules):
                self._entries[key] = cached
                self._stats["hits"] += 1
                result = copy.deepcopy(cached)
                result["adaptive_route"] = "certificate_reuse"
                return result
            self._stats["invalid_certificates"] += 1
        self._stats["misses"] += 1
        result = self.store.ask(query, max_answers=max_answers,
                                hypothetical_facts=hypothetical_facts,
                                withheld_episode_ids=withheld_episode_ids,
                                diagnostics=diagnostics, rule_scope="relevant")
        result["adaptive_route"] = "inference" if not bypass else "bypass"
        if not bypass and self._report_valid(query, result, facts, rules):
            self._entries[key] = copy.deepcopy(result)
            while len(self._entries) > self.max_entries:
                self._entries.popitem(last=False)
                self._stats["evictions"] += 1
        return result

    def clear(self):
        self._entries.clear()

    def stats(self):
        return {**self._stats, "entries": len(self._entries), "max_entries": self.max_entries}
