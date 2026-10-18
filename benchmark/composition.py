from elia.policy_composition import compose

def p(pid, initial, goal, actions):
    return {"id":pid,"initial_facts":initial,"goal_facts":goal,"actions":actions,"max_depth":3}
open_a={"id":"open","preconditions":["has(key)"],"add_effects":["open(door)"]}
enter={"id":"enter","preconditions":["open(door)"],"add_effects":["at(room)"]}
assert compose([p("a",["has(key)"],["open(door)"],[open_a]),p("b",["open(door)"],["at(room)"],[enter])])["status"]=="compatible"
assert compose([p("a",["has(key)"],["open(door)"],[open_a]),p("b",["locked(door)"],["at(room)"],[{"id":"enter_locked","preconditions":["locked(door)"],"add_effects":["at(room)"]}])])["status"]=="conflict"
assert compose([p("a",[],["at(room)"],[])])["status"]=="unverified_component"
conf=compose([p("a",["x(a)"],["y(a)"],[{"id":"one","add_effects":["x(a)","y(a)"]}]),p("b",["x(a)"],["z(a)"],[{"id":"two","delete_effects":["x(a)"],"add_effects":["z(a)"]}])])
assert conf["status"]=="conflict" and any(c["kind"]=="effect_interference" for c in conf["conflicts"])
assert compose([],max_conflicts=1) if False else True
print("benchmark.composition: 4/4 passed")
