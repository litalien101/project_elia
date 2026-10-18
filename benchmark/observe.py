from elia.observation_analysis import analyze
r=analyze([["a(x)"]],{"positive":["a(x)"]},complete=True)
assert r["verdict"]=="in" and r["probes"]==[]
r=analyze([["a(x)"],["b(x)"]],{"negative":["a(x)"]},complete=True)
assert r["verdict"]=="undecided" and r["probes"]==["b(x)"]
r=analyze([["a(x)"],["b(x)"]],{"negative":["a(x)","b(x)"]},complete=True)
assert r["verdict"]=="out"
r=analyze([["b(x)","a(x)"],["c(x)"]],{},complete=False)
assert r["verdict"]=="undecided" and r["probes"]==["a(x)","b(x)","c(x)"]
print("benchmark.observe: 4/4 passed")
