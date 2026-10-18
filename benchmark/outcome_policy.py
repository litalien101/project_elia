"""Checks for bounded outcome policy selection."""
from elia.outcome_policy import OutcomePolicy
def run():
    p=OutcomePolicy(min_samples=2,max_entries=4,clock=lambda:1.0)
    assert p.rank(policy="route",context="query",candidates=["baseline","cache"])["selected"]=="baseline"
    assert not p.record(decision_id="u",policy="route",context="query",action="cache",label="success",validator_ok=False)
    assert p.snapshot()["entries"]==0
    for i in range(3): assert p.record(decision_id="s{}".format(i),policy="route",context="query",action="cache",label="success",validator_ok=True,evidence_digest="sha256:x")
    assert p.rank(policy="route",context="query",candidates=["baseline","cache"])["selected"]=="cache"
    assert not p.record(decision_id="s0",policy="route",context="query",action="cache",label="success",validator_ok=True)
    assert p.record(decision_id="f",policy="route",context="query",action="cache",label="failure",validator_ok=True)
    assert p.snapshot()["decisions"]==4
    assert p.rank(policy="route",context="other",candidates=["baseline","cache"])["selected"]=="baseline"
    print("outcome policy benchmark: 6/6 passed")
if __name__=="__main__": run()
