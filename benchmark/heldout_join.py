"""Differential held-out check for the selective Horn join planner."""
import importlib.util
import importlib.machinery
import json
import random
import statistics
import tempfile
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "elia" / "reasoning.py.pre-selective-20261015"
CURRENT = ROOT / "elia" / "reasoning.py"

def load(name, path):
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

def proof_shape(node):
    result = {"type": node.get("type"), "statement": node.get("statement")}
    if node.get("type") == "fact":
        result["evidence_statements"] = [node.get("statement")]
    if node.get("type") == "inference":
        result["rule"] = node.get("rule")
        result["source"] = node.get("source")
        result["because"] = [proof_shape(child) for child in node.get("because", [])]
    if node.get("type") == "hypothesis":
        result["assumption"] = node.get("assumption")
    return result

def build(mod, seed):
    rng = random.Random(seed)
    home = Path(tempfile.mkdtemp(prefix="elia-heldout-"))
    store = mod.ReasoningStore(home)
    episode = store.add_source("heldout-seed-{}".format(seed))
    constants = ["item{}".format(n) for n in range(30)]
    for value in constants:
        store.add_fact("p({})".format(value), "p", episode)
    for value in rng.sample(constants, 7 + seed % 17):
        store.add_fact("q({})".format(value), "q", episode)
    for value in rng.sample(constants, 4 + seed % 13):
        store.add_fact("r({})".format(value), "r", episode)
    for value in rng.sample(constants, 3 + seed % 9):
        store.add_fact("s({})".format(value), "s", episode)
    store.add_rule("p(X)&q(X) -> pq(X)", "join-pq", episode)
    store.add_rule("pq(X)&r(X) -> out(X)", "join-out", episode)
    store.add_rule("s(X) -> out2(X)", "single-out", episode)
    store.add_rule("p(X)&p(X) -> dup(X)", "self-join", episode)
    return store

def build_deterministic(mod, seed):
    original = mod.uuid.uuid4
    counter = [1]
    def fixed_uuid4():
        value = uuid.UUID(int=counter[0])
        counter[0] += 1
        return value
    mod.uuid.uuid4 = fixed_uuid4
    try:
        return build(mod, seed)
    finally:
        mod.uuid.uuid4 = original


def snapshot(store, query):
    counts = (len(store.facts()), len(store.rules()), len(store.sources()))
    report = store.ask(query, max_answers=50)
    unchanged = counts == (len(store.facts()), len(store.rules()), len(store.sources()))
    answers = []
    for answer in report["answers"]:
        answers.append({"bindings": answer["bindings"], "conclusion": answer["conclusion"], "proof": proof_shape(answer["proof"])})
    answers.sort(key=lambda item: item["conclusion"])
    return {"status": report["status"], "answers": answers, "derived_facts": report["derived_facts"], "search_complete": report["search_complete"], "match_attempts": report["match_attempts"], "unchanged": unchanged}

def main():
    old = load("elia_reasoning_baseline", BASELINE)
    new = load("elia_reasoning_current", CURRENT)
    queries = ("out(X)", "out2(X)", "dup(X)")
    mismatches = []
    improvements = 0
    store_counts_unchanged = True
    old_attempts = []
    new_attempts = []
    for seed in range(30):
        for query in queries:
            before = snapshot(build_deterministic(old, seed), query)
            after = snapshot(build_deterministic(new, seed), query)
            old_attempts.append(before["match_attempts"])
            new_attempts.append(after["match_attempts"])
            if not before["unchanged"] or not after["unchanged"]:
                store_counts_unchanged = False
            if before["status"] != after["status"] or before["answers"] != after["answers"] or before["derived_facts"] != after["derived_facts"] or before["search_complete"] != after["search_complete"]:
                mismatches.append({"seed": seed, "query": query, "before": before, "after": after})
            if after["match_attempts"] < before["match_attempts"]:
                improvements += 1
    print(json.dumps({"datasets": 30, "queries_per_dataset": len(queries), "comparisons": len(old_attempts), "mismatches": mismatches, "improved_comparisons": improvements, "baseline_attempts_total": sum(old_attempts), "optimized_attempts_total": sum(new_attempts), "baseline_attempts_median": statistics.median(old_attempts), "optimized_attempts_median": statistics.median(new_attempts), "all_store_counts_unchanged": store_counts_unchanged}, indent=2))

if __name__ == "__main__":
    main()
