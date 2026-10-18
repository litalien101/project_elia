from elia.observation_reconcile import reconcile
move={"id":"move","preconditions":["ready(x)"],"add_effects":["at(x)"]}
pol={"id":"p","goal_facts":["at(x)"],"actions":[move],"max_depth":2}
assert reconcile([["ready(x)"],["ready(x)","blocked(x)"]],{"negative":["blocked(x)"]},[pol])["status"]=="reconciled"
pa={"id":"a","goal_facts":["at(x)"],"actions":[{"id":"clear_move","preconditions":["ready(x)","clear(x)"],"add_effects":["at(x)"]}],"max_depth":2}
pb={"id":"b","goal_facts":["safe(x)"],"actions":[{"id":"safe","preconditions":["ready(x)","blocked(x)"],"add_effects":["safe(x)"]}],"max_depth":2}
r=reconcile([["ready(x)","clear(x)"],["ready(x)","blocked(x)"]],{},[pa,pb])
assert r["status"]=="guarded_handoff"
assert reconcile([["ready(x)"]],{},[])["status"]=="ambiguous"
assert reconcile([["ready(x)"]],{"positive":["missing(x)"]},[pol])["status"]=="unreconcilable"
print("benchmark.reconcile: 4/4 passed")
