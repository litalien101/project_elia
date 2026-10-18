"""Independent held-out recursive and edge-case differential suite."""
import json
import re
import tempfile
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from elia.reasoning import ReasoningStore
from benchmark.reasoning import _verify_proof
ATOM_RE = re.compile(r"^([a-z][a-z0-9_]*)\(([^)]*)\)$")
CASES = [
 {"id":"long_chain","facts":["edge(n0,n1)","edge(n1,n2)","edge(n2,n3)","edge(n3,n4)","edge(n4,n5)","edge(n5,n6)","edge(n6,n7)","edge(n7,n8)","edge(n8,n9)","edge(n9,n10)","edge(n10,n11)","edge(n11,n12)","edge(n12,n13)","edge(n13,n14)"],"rules":["edge(X,Y) -> reach(X,Y)","reach(X,Y)&edge(Y,Z) -> reach(X,Z)"],"query":"reach(n0,Z)"},
 {"id":"two_node_cycle","facts":["edge(a,b)","edge(b,a)"],"rules":["edge(X,Y) -> reach(X,Y)","reach(X,Y)&edge(Y,Z) -> reach(X,Z)"],"query":"reach(a,Y)"},
 {"id":"seeded_recursive_component","facts":["seed(a)","link(a,b)","link(b,c)","link(x,y)"],"rules":["seed(X) -> reach(X)","reach(X)&link(X,Y) -> reach(Y)"],"query":"reach(Y)"},
 {"id":"duplicate_and_disconnected","facts":["p(a)","p(a)","p(c)","isolated(z)"],"rules":["p(X) -> q(X)"],"query":"q(Y)"},
 {"id":"empty_relation","facts":["p(a)","p(b)"],"rules":["p(X) -> q(X)"],"query":"q(z)"},
 {"id":"self_cycle","facts":["edge(a,a)","edge(b,c)"],"rules":["edge(X,Y) -> reach(X,Y)","reach(X,Y)&edge(Y,Z) -> reach(X,Z)"],"query":"reach(a,Y)"},
 {"id":"disconnected_recursive_components","facts":["edge(a,b)","edge(x,y)","edge(y,z)"],"rules":["edge(X,Y) -> reach(X,Y)","reach(X,Y)&edge(Y,Z) -> reach(X,Z)"],"query":"reach(x,Y)"},
 {"id":"canonical_answer_cap","facts":["p(c)","p(a)","p(e)","p(b)","p(d)"],"rules":["p(X) -> out(X)"],"query":"out(Y)","max_answers":2},
]
def parse_atom(text):
    match=ATOM_RE.fullmatch(text)
    if not match: raise ValueError("invalid atom: "+text)
    args=tuple(part.strip() for part in match.group(2).split(",")) if match.group(2) else ()
    return match.group(1),args
def parse_rule(text):
    left,right=(part.strip() for part in text.split("->"))
    return tuple(parse_atom(part.strip()) for part in left.split("&")),parse_atom(right)
def unify(pattern,ground,bindings):
    if pattern[0]!=ground[0] or len(pattern[1])!=len(ground[1]): return None
    result=dict(bindings)
    for wanted,actual in zip(pattern[1],ground[1]):
        if wanted[:1].isupper():
            if wanted in result and result[wanted]!=actual: return None
            result[wanted]=actual
        elif wanted!=actual: return None
    return result
def instantiate(atom,bindings): return atom[0],tuple(bindings.get(term,term) for term in atom[1])
def show(atom): return "{}({})".format(atom[0],",".join(atom[1]))
def reference_closure(facts,rules):
    known={parse_atom(item) for item in facts}; parsed=[parse_rule(item) for item in rules]
    for _ in range(40):
        additions=set()
        for body,head in parsed:
            bindings_list=[{}]
            for pattern in body:
                next_bindings=[]
                for bindings in bindings_list:
                    for fact in known:
                        merged=unify(pattern,fact,bindings)
                        if merged is not None: next_bindings.append(merged)
                bindings_list=next_bindings
                if not bindings_list: break
            additions.update(instantiate(head,bindings) for bindings in bindings_list)
        fresh=additions-known
        if not fresh: return known
        known.update(fresh)
    raise AssertionError("reference evaluator did not converge")
def expected_answers(case):
    query=parse_atom(case["query"]); closure=reference_closure(case["facts"],case["rules"]); rows=[]
    for fact in closure:
        bindings=unify(query,fact,{})
        if bindings is not None: rows.append({"bindings":dict(sorted(bindings.items())),"conclusion":show(fact)})
    rows.sort(key=lambda row:(row["conclusion"],json.dumps(row["bindings"],sort_keys=True)))
    return rows[:case.get("max_answers",20)]
def run_case(case):
    home=Path(tempfile.mkdtemp(prefix="elia-recursive-"))/case["id"]; store=ReasoningStore(home); episode=store.add_source("synthetic-"+case["id"])
    for atom in case["facts"]: store.add_fact(atom,"synthetic fact",episode)
    for rule in case["rules"]: store.add_rule(rule,"synthetic rule",episode)
    before=(len(store.facts()),len(store.rules()),len(store.sources())); report=store.ask(case["query"],max_answers=case.get("max_answers",20)); after=(len(store.facts()),len(store.rules()),len(store.sources()))
    observed=[{"bindings":dict(sorted(row["bindings"].items())),"conclusion":row["conclusion"]} for row in report["answers"]]; expected=expected_answers(case)
    facts={row["id"]:row for row in store.facts()}; rules={row["id"]:row for row in store.rules()}; proof_counts={"fact_nodes":0,"rule_nodes":0}
    for answer in report["answers"]: _verify_proof(answer["proof"],facts,rules,proof_counts)
    checks={"answers_match_reference":observed==expected,"status_matches_reference":report["status"]==("proved" if expected else "unknown"),"proofs_validate":True,"persistent_counts_unchanged":before==after,"search_complete":report["search_complete"]}
    return {"id":case["id"],"passed":all(checks.values()),"checks":checks,"expected_answers":expected,"observed_answers":observed,"derived_facts":report["derived_facts"],"rounds":report["rounds"]}
def main():
    results=[run_case(case) for case in CASES]; print(json.dumps({"suite":"recursive_heldout","cases":len(results),"passed":sum(result["passed"] for result in results),"results":results},indent=2,sort_keys=True))
    if any(not result["passed"] for result in results): raise SystemExit(1)
if __name__=="__main__": main()
