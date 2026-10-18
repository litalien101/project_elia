"""Synthetic regression checks for exact bounded dead-end memoization."""
from elia.nogood import NogoodTable
from elia.planning import plan


def check(label, condition):
    if not condition:
        raise AssertionError(label)
    return label


def main():
    initial = ["seed(a)"]
    goals = ["goal(a)"]
    actions = [{"id": "needs-goal", "preconditions": ["goal(a)"], "add_effects": ["done(a)"]}]
    table = NogoodTable(max_entries=2, ttl_cycles=3)
    first = plan(initial, goals, actions, nogoods=table)
    second = plan(initial, goals, actions, nogoods=table)
    checks = [check("same result", first["status"] == second["status"] == "no_plan"),
              check("exact hit", second["diagnostics"]["nogood_hits"] == 1)]
    other = plan([], ["done(a)"], [{"id": "make", "add_effects": ["done(a)"]}], nogoods=table)
    checks.append(check("found path preserved", other["status"] == "found"))
    table.begin_cycle("manual")
    table.record("manual", ["a"])
    checks.append(check("namespace isolation", not table.contains("other", ["a"])))
    table.begin_cycle("manual")
    table.begin_cycle("manual")
    table.begin_cycle("manual")
    checks.append(check("ttl expiry", not table.contains("manual", ["a"])))
    renamed = NogoodTable(max_entries=8, ttl_cycles=8)
    impossible = lambda name: [{"id": "needs-goal", "preconditions": ["goal({})".format(name)], "add_effects": ["done({})".format(name)]}]
    first_named = plan(["seed(alice)"], ["goal(alice)"], impossible("alice"), nogoods=renamed)
    second_named = plan(["seed(bob)"], ["goal(bob)"], impossible("bob"), nogoods=renamed)
    checks.append(check("renamed skeleton hit", first_named["status"] == second_named["status"] == "no_plan" and second_named["diagnostics"]["nogood_hits"] == 1))
    shadows = NogoodTable(max_entries=16, ttl_cycles=8)
    shadow_actions = [
        {"id": "noise-b", "preconditions": ["seed(a)"], "add_effects": ["noise(b)", "junk(b)"], "delete_effects": ["seed(a)"]},
        {"id": "noise-c", "preconditions": ["seed(a)"], "add_effects": ["noise(b)", "junk(c)"], "delete_effects": ["seed(a)"]},
        {"id": "make-goal", "preconditions": ["seed(a)", "noise(b)"], "add_effects": ["goal(a)"]},
    ]
    shadowed = plan(["seed(a)"], ["goal(a)"], shadow_actions,
                    max_depth=2, nogoods=shadows)
    checks.append(check("causal shadow hit", shadowed["status"] == "no_plan" and
                        shadowed["diagnostics"]["nogood_hits"] >= 1))
    print("nogood: {}/{} passed".format(len(checks), len(checks)))


if __name__ == "__main__":
    main()
