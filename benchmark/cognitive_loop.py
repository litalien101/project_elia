"""Synthetic integration checks for ELIA's bounded cognitive loop."""
import json
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.cognitive_loop import CognitiveLoop, CognitiveLoopError
from elia.reasoning import ReasoningStore


def main():
    store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-loop-")))
    episode = store.add_source("loop-synthetic")
    store.add_fact("edge(a,b)", "fact", episode)
    store.add_rule("edge(X,Y) -> reach(X,Y)", "rule", episode)
    before = (len(store.facts()), len(store.rules()), len(store.sources()))
    loop = CognitiveLoop(store=store)
    checks = []

    first = loop.process({"id":"q1", "kind":"query", "query":"reach(a,Z)", "urgency":40})
    assert first["schema"] == "CognitiveCycle.v1" and first["result"]["status"] == "proved"
    assert first["broadcast"]["channels"] == ["inference", "planning", "abduction", "reflection"]
    assert first["episode"]["outcome"] == "success"
    checks.append("query broadcast and proof")

    second = loop.process({"id":"q2", "kind":"query", "query":"reach(a,Z)"})
    assert second["result"].get("subgoal_route") == "certificate_reuse" or second["result"].get("adaptive_route") == "certificate_reuse"
    checks.append("shared subgoal or adaptive reuse through loop")

    support = loop.process({"id":"s1", "kind":"support", "query":"reach(a,Z)"})
    assert support["result"]["status"] == "complete" and support["result"]["evaluations"]
    checks.append("support sensitivity route")

    intervention = loop.process({"id":"i1", "kind":"intervene", "query":"reach(a,c)",
                                 "interventions":[{"fact":"edge(a,c)", "cost":2}]})
    assert intervention["result"]["status"] == "optimal_within_budget"
    checks.append("counterfactual intervention route")

    policy = loop.process({"id":"pol1", "kind":"policy", "initial_facts":["door_closed()"],
                           "goal_facts":["safe()"], "actions":[
                               {"id":"inspect", "pre":["door_closed()"], "outcomes":[
                                   {"observation":"open", "add":["door_open()"], "delete":["door_closed()"]},
                                   {"observation":"blocked", "add":["door_jammed()"], "delete":["door_closed()"]}]},
                               {"id":"unlock", "pre":["door_jammed()"], "add":["door_open()"], "delete":["door_jammed()"]},
                               {"id":"enter", "pre":["door_open()"], "add":["safe()"]}]})
    assert policy["result"]["status"] == "found"
    checks.append("conditional policy route")

    diagnosis_store = ReasoningStore(Path(tempfile.mkdtemp(prefix="elia-loop-diagnose-")))
    ep2 = diagnosis_store.add_source("diagnosis")
    diagnosis_store.add_rule("rain(x) -> wet(x)", "rule", ep2)
    diagnosis_loop = CognitiveLoop(store=diagnosis_store)
    diagnosis = diagnosis_loop.process({"id":"d1", "kind":"diagnose", "query":"wet(x)", "assumables":["rain(x)"]})
    assert diagnosis["result"]["status"] == "complete" and diagnosis["result"]["diagnoses"]
    checks.append("diagnostic route")

    plan = loop.process({"id":"p1", "kind":"plan", "initial_facts":["at(a,home)"], "goal_facts":["at(a,office)"], "actions":[{"id":"walk", "pre":["at(a,home)"], "add":["at(a,office)"], "delete":["at(a,home)"]}]})
    assert plan["result"]["status"] == "found" and plan["result"]["actions"][0]["id"] == "walk"
    checks.append("planning route")
    plan_again = loop.process({"id":"p2", "kind":"plan", "initial_facts":["at(a,home)"], "goal_facts":["at(a,office)"], "actions":[{"id":"walk", "pre":["at(a,home)"], "add":["at(a,office)"], "delete":["at(a,home)"]}]})
    assert plan_again["result"].get("subgoal_route") == "certificate_reuse"
    checks.append("cross-cycle planning certificate reuse")

    what_if = loop.process({"id":"w1", "kind":"what_if", "query":"reach(a,Z)", "assumptions":["edge(b,c)"]})
    assert what_if["result"]["persistent_knowledge_changed"] is False
    checks.append("what-if isolation")

    replay = loop.replay()
    assert replay["rules_mutated"] is False and len(replay["episodes"]) >= 4
    checks.append("replay is append-only")
    assert before == (len(store.facts()), len(store.rules()), len(store.sources()))
    checks.append("persistent store unchanged")

    try:
        loop.process({"kind":"unknown"})
    except CognitiveLoopError:
        checks.append("invalid route rejected")
    else:
        raise AssertionError("invalid route accepted")
    print(json.dumps({"suite":"cognitive_loop","checks":len(checks),"passed":len(checks),"results":checks}, indent=2))

if __name__ == "__main__":
    main()
