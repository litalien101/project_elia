"""Bounded deterministic observation/probe strategy over envelope supports."""
from elia.observation_analysis import analyze
from elia.reasoning import ReasoningError, parse_atom, show_atom

MAX_DEPTH = 8
MAX_NODES = 512

def _ground(v): return show_atom(parse_atom(v, allow_variables=False))

def plan(supports, observations=None, costs=None, max_depth=3, max_nodes=MAX_NODES):
    if not isinstance(supports,(list,tuple)) or not isinstance(observations or {},dict): raise ReasoningError("invalid observation strategy input")
    if not 0 <= max_depth <= MAX_DEPTH or not 1 <= max_nodes <= MAX_NODES: raise ReasoningError("strategy bounds exceeded")
    costs=costs or {}; pos={_ground(v) for v in (observations or {}).get("positive",[])}; neg={_ground(v) for v in (observations or {}).get("negative",[])}
    supports=[set(_ground(v) for v in s) for s in supports]; nodes=0; steps=[]; current=(pos,neg)
    for _ in range(max_depth):
        if nodes >= max_nodes: break
        report=analyze([sorted(s) for s in supports],{"positive":sorted(current[0]),"negative":sorted(current[1])},complete=False)
        if report["verdict"] in ("in","out") or not report["probes"]: break
        candidates=[]
        for atom in report["probes"]:
            cost=float(costs.get(atom,1)); branches=[]
            for value in (True,False):
                p=set(current[0]); n=set(current[1]); (p if value else n).add(atom)
                live=sum(1 for s in supports if not (s & n))
                branches.append(live)
            candidates.append((max(branches), cost, atom, min(branches)))
        _,cost,atom,_=min(candidates,key=lambda x:(x[0],x[1],x[2]))
        steps.append({"atom":atom,"cost":cost,"worst_case_live_supports":min(x[0] for x in candidates)})
        # Strategy is a ranked recommendation; continue ranking under current unknown state only.
        nodes += 1
        current=(set(current[0]),set(current[1])); current[0].add(atom)
    status="optimal_within_budget" if nodes < max_nodes else "bounded_exhausted"
    return {"schema":"ObservationStrategy.v1","status":status,"steps":steps,"nodes":nodes,"persistent_reasoning_mutated":False}
