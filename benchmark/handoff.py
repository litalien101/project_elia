from elia.policy_handoff import verify
assert verify(["open(door)"],["open(door)"])["status"] == "verified"
r=verify(["open(door)"],["open(door)","has(key)"])
assert r["status"] == "refuted" and r["missing"] == ["has(key)"]
r=verify(["open(door)"],["open(door)","has(key)"],complete=False)
assert r["status"] == "unknown"
r=verify(["open(door)"],["open(door)"],["open(door)"])
assert r["status"] == "refuted" and r["forbidden"] == ["open(door)"]
print("benchmark.handoff: 4/4 passed")
