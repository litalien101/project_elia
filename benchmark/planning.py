"""Synthetic checks for ELIA's bounded isolated planner."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.planning import plan


def check(name, condition):
    if not condition:
        raise AssertionError(name)
    return name


def main():
    checks = []
    initial = ["at(agent,home)", "has(agent,key)", "road(home,store)", "road(store,office)"]
    actions = [
        {"id": "walk-home-store", "pre": ["at(agent,home)", "road(home,store)"], "add": ["at(agent,store)"], "delete": ["at(agent,home)"]},
        {"id": "walk-store-office", "pre": ["at(agent,store)", "road(store,office)"], "add": ["at(agent,office)"], "delete": ["at(agent,store)"]},
    ]
    before = list(initial)
    result = plan(initial, ["at(agent,office)"], actions, max_depth=4)
    checks.append(check("two-step plan", result["status"] == "found" and [step["id"] for step in result["actions"]] == ["walk-home-store", "walk-store-office"]))
    checks.append(check("state isolation", initial == before))

    derived = plan(["at(agent,office)"], ["ready(agent)"], [{"id": "noop", "pre": ["at(agent,office)"], "add": ["ready(agent)"], "delete": []}], ["at(X,office) -> ready(X)"], max_depth=1)
    checks.append(check("derived goal", derived["status"] == "found" and derived["actions"] == []))

    missing = plan(["at(agent,home)"], ["at(agent,office)"], actions, max_depth=4)
    checks.append(check("missing key or route is no plan", missing["status"] == "no_plan" and
                        missing["diagnostics"]["pruned_reason"] == "relaxed_goal_fact_unreachable"))

    bounded = plan(initial, ["at(agent,office)"], actions, max_depth=1)
    checks.append(check("depth bound is explicit", bounded["status"] == "limit_reached"))

    stale = plan(["support(a)"], ["done(a)"], [
        {"id": "remove-support", "pre": ["support(a)"], "add": ["trigger(a)"], "delete": ["support(a)"]},
        {"id": "inspect-support", "pre": ["trigger(a)", "support(a)"], "add": ["done(a)"], "delete": []},
    ], max_depth=3)
    checks.append(check("deleted support is not stale", stale["status"] == "no_plan"))

    cycle = plan(["at(agent,a)"], ["at(agent,z)"], [
        {"id": "a-to-b", "pre": ["at(agent,a)"], "add": ["at(agent,b)"], "delete": ["at(agent,a)"]},
        {"id": "b-to-a", "pre": ["at(agent,b)"], "add": ["at(agent,a)"], "delete": ["at(agent,b)"]},
    ], max_depth=8, max_expansions=20)
    checks.append(check("cycles terminate", cycle["status"] in ("no_plan", "limit_reached") and cycle["diagnostics"]["expanded_nodes"] <= 20))

    reordered = plan(initial, ["at(agent,office)"], list(reversed(actions)), ["road(X,Y) -> connected(X,Y)"], max_depth=4)
    checks.append(check("deterministic action ordering", reordered["actions"] == result["actions"]))

    gradient = plan(["seed(a)"], ["goal(a)"], [
        {"id": "aaa-distractor", "pre": ["seed(a)"], "add": ["noise(a)"], "delete": ["seed(a)"]},
        {"id": "zzz-goal", "pre": ["seed(a)"], "add": ["goal(a)"], "delete": ["seed(a)"]},
    ], max_depth=2)
    checks.append(check("goal-gradient ordering", gradient["status"] == "found" and
                        gradient["actions"][0]["id"] == "zzz-goal" and
                        gradient["diagnostics"]["expanded_nodes"] == 1))

    distractors = [{"id": "unused-{}".format(i), "pre": ["unrelated{}(a)".format(i)], "add": ["noise(a)"]} for i in range(40)]
    indexed = plan(["seed(a)"], ["goal(a)"], distractors + [{"id": "make-goal", "pre": ["seed(a)"], "add": ["goal(a)"]}], max_depth=1)
    checks.append(check("causal action index", indexed["status"] == "found" and
                        indexed["diagnostics"]["candidate_scans"] < len(distractors) + 1))

    unreachable = plan(["seed(a)"], ["never(a)"], [], max_depth=8)
    checks.append(check("unreachable predicate precheck", unreachable["status"] == "no_plan" and
                        unreachable["diagnostics"]["expanded_nodes"] == 0 and
                        unreachable["diagnostics"]["pruned_reason"] == "unreachable_goal_predicate"))
    print(json.dumps({"suite": "planning", "checks": len(checks), "passed": len(checks), "results": checks}, indent=2))

if __name__ == "__main__":
    main()
