"""Synthetic checks for bounded abductive diagnosis."""
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.abduction import diagnose
from elia.reasoning import ReasoningStore
from benchmark.reasoning import _verify_proof


def make_store(facts=(), rules=()):
    store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-abduction-")))
    episode = store.add_source("synthetic-abduction")
    for atom in facts:
        store.add_fact(atom, "synthetic fact", episode)
    for rule in rules:
        store.add_rule(rule, "synthetic rule", episode)
    return store


def verify(store, result):
    facts = {row["id"]: row for row in store.facts()}
    rules = {row["id"]: row for row in store.rules()}
    for diagnosis in result["diagnoses"]:
        counts = {"fact_nodes": 0, "rule_nodes": 0, "hypothesis_nodes": 0}
        _verify_proof(diagnosis["proof"], facts, rules, counts, assumptions=set(diagnosis["assumptions"]))


def main():
    checks = []
    store = make_store(rules=["rain(x) -> wet_floor(x)", "sprinkler(x) -> wet_floor(x)"])
    before = (len(store.facts()), len(store.rules()), len(store.sources()))
    result = diagnose(store, "wet_floor(x)", [{"atom": "rain(x)", "cost": 1}, {"atom": "sprinkler(x)", "cost": 2}])
    verify(store, result)
    checks.append("two minimal explanations") if result["status"] == "complete" and [d["assumptions"] for d in result["diagnoses"]] == [["rain(x)"], ["sprinkler(x)"]] else (_ for _ in ()).throw(AssertionError("two minimal explanations"))
    checks.append("proofs validate")
    checks.append("store unchanged") if before == (len(store.facts()), len(store.rules()), len(store.sources())) and not result["persistent_knowledge_changed"] else (_ for _ in ()).throw(AssertionError("store unchanged"))

    unsupported = diagnose(store, "engine_failed(x)", [{"atom": "rain(x)"}])
    if unsupported["status"] != "no_explanation" or unsupported["diagnoses"]:
        raise AssertionError("unsupported goal")
    checks.append("undeclared goal rejected")

    constrained_store = make_store(facts=["drought(x)"], rules=["rain(x) -> wet_floor(x)", "sprinkler(x) -> wet_floor(x)"])
    constrained = diagnose(constrained_store, "wet_floor(x)", [{"atom": "rain(x)"}, {"atom": "sprinkler(x)"}], constraints=[["sprinkler(x)", "drought(x)"]])
    if constrained["status"] != "complete" or [d["assumptions"] for d in constrained["diagnoses"]] != [["rain(x)"]]:
        raise AssertionError("constraint filtering")
    checks.append("constraints filter candidates")

    redundant = diagnose(store, "wet_floor(x)", [{"atom": "rain(x)"}, {"atom": "sprinkler(x)"}], max_results=5)
    if any(set(d["assumptions"]) == {"rain(x)", "sprinkler(x)"} for d in redundant["diagnoses"]):
        raise AssertionError("superset retained")
    checks.append("supersets pruned")

    capped = diagnose(store, "wet_floor(x)", [{"atom": "rain(x)"}, {"atom": "sprinkler(x)"}], max_candidates=2)
    if capped["status"] != "truncated":
        raise AssertionError("candidate bound")
    checks.append("candidate limit reported")

    proved = make_store(facts=["wet_floor(x)"], rules=[])
    already = diagnose(proved, "wet_floor(x)", [{"atom": "rain(x)"}])
    if already["status"] != "complete" or not already["diagnoses"] or already["diagnoses"][0]["assumptions"] != []:
        raise AssertionError("already proved")
    checks.append("already proved uses empty assumptions")
    print(json.dumps({"suite": "abduction", "checks": len(checks), "passed": len(checks), "results": checks}, indent=2))

if __name__ == "__main__":
    main()
