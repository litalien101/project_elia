from elia.observation_strategy import plan
r=plan([["a(x)"],["b(x)"],["a(x)","b(x)"]],costs={"a(x)":2,"b(x)":1},max_depth=2)
assert r["status"]=="optimal_within_budget" and r["steps"]
assert r["steps"][0]["atom"]=="a(x)" or r["steps"][0]["atom"]=="b(x)"
assert plan([["a(x)"]],{"positive":["a(x)"]})["steps"]==[]
assert plan([["a(x)"],["b(x)"]],max_depth=0)["steps"]==[]
assert plan([["a(x)"],["b(x)"], ["c(x)"]],max_depth=1)["nodes"]==1
print("benchmark.strategy: 4/4 passed")
