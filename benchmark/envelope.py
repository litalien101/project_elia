from elia.validity_envelope import compute, distance

actions=[{"id":"open","preconditions":["has(key)"],"add_effects":["open(door)"]},{"id":"enter","preconditions":["open(door)"],"add_effects":["at(room)"]}]

def check(name, env, status, supports):
    assert env["status"] == status, (name, env)
    assert env["supports"] == supports, (name, env)
    return 1

n=0
n += check("minimal", compute([], ["at(room)"], actions, ["has(key)", "spare(x)"], max_depth=3), "complete", [["has(key)"]])
assert distance(compute([], ["at(room)"], actions, ["has(key)", "spare(x)"], max_depth=3), []) == 1
n += check("base", compute(["has(key)"], ["at(room)"], actions, ["has(key)"], max_depth=3), "complete", [["has(key)"]])
n += check("none", compute([], ["at(room)"], actions, ["spare(x)"], max_depth=3), "no_valid_world", [])
assert compute([], ["at(room)"], actions, ["has(key)", "spare(x)"], max_worlds=1, max_depth=3)["status"] == "bounded_exhausted"
n += 1
# A conditional policy must succeed in every modeled outcome to count as valid.
conditional=[{"id":"open","preconditions":["has(key)"],"outcomes":[{"observation":"ok","add":["open(door)"]},{"observation":"jam","add":[]}]},{"id":"enter","preconditions":["open(door)"],"add_effects":["at(room)"]}]
assert compute([], ["at(room)"], conditional, ["has(key)"], max_depth=3)["status"] == "no_valid_world"
n += 1
print("benchmark.envelope: {}/5 passed".format(n))
