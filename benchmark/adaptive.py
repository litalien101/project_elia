"""Synthetic correctness and speed checks for certificate-guarded reuse."""
import json
import sys
import tempfile
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.adaptive import VerifiedProofCache
from elia.reasoning import ReasoningStore


def make_store():
    store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-adaptive-")))
    ep = store.add_source("adaptive-synthetic")
    for atom in ("edge(a,b)", "edge(b,c)", "edge(c,d)"):
        store.add_fact(atom, "synthetic fact", ep)
    store.add_rule("edge(X,Y) -> reach(X,Y)", "direct", ep)
    store.add_rule("reach(X,Y)&edge(Y,Z) -> reach(X,Z)", "recursive", ep)
    return store, ep


def comparable(report):
    return {key: report[key] for key in ("status", "answers", "answers_truncated", "derived_facts", "rounds", "search_complete")}


def main():
    checks = []
    store, ep = make_store()
    cache = VerifiedProofCache(store, max_entries=2)
    direct = store.ask("reach(a,Z)")
    first = cache.ask("reach(a,Z)")
    second = cache.ask("reach(a,Z)")
    assert comparable(first) == comparable(direct) and first["adaptive_route"] == "inference"
    assert comparable(second) == comparable(direct) and second["adaptive_route"] == "certificate_reuse"
    assert cache.stats()["hits"] == 1 and cache.stats()["validations"] == 1
    checks.append("reused proof equals direct inference")

    bypass = cache.ask("reach(a,Z)", hypothetical_facts=["edge(d,e)"])
    assert bypass["adaptive_route"] == "bypass"
    checks.append("temporary hypotheses bypass cache")

    store.add_fact("noise(unrelated)", "mutation", ep)
    changed = cache.ask("reach(a,Z)")
    assert changed["adaptive_route"] == "inference" and comparable(changed) == comparable(direct)
    checks.append("snapshot mutation invalidates reuse")

    decoy_store, decoy_ep = make_store()
    for number in range(50):
        decoy_store.add_rule("missing{}(X) -> unused{}(X)".format(number, number), "decoy", decoy_ep)
    full = decoy_store.ask("reach(a,Z)", diagnostics=True)
    sliced = VerifiedProofCache(decoy_store).ask("reach(a,Z)", diagnostics=True)
    assert len(sliced["diagnostics"]["rules"]) < len(full["diagnostics"]["rules"])
    assert comparable(sliced) == comparable(full)
    checks.append("relevance slicing preserves answers")

    unique = VerifiedProofCache(store, max_entries=1)
    unique.ask("reach(a,Z)")
    unique.ask("reach(b,Z)")
    assert unique.stats()["evictions"] == 1 and unique.stats()["entries"] == 1
    checks.append("bounded eviction")

    start = time.perf_counter()
    for _ in range(20):
        cache.ask("reach(a,Z)")
    elapsed = time.perf_counter() - start
    assert cache.stats()["hits"] >= 20
    checks.append("repeated queries hit certificate cache")
    print(json.dumps({"suite":"adaptive","checks":len(checks),"passed":len(checks),"results":checks,"stats":cache.stats(),"repeat_seconds":elapsed}, indent=2))

if __name__ == "__main__":
    main()
