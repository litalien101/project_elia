"""Bounded observation-conditioned belief reconciliation for verified policies."""
from elia.policy import synthesize
from elia.reasoning import ReasoningError, parse_atom, show_atom

MAX_STATES = 512
MAX_POLICIES = 16


def _ground(v):
    return show_atom(parse_atom(v, allow_variables=False))


def reconcile(candidate_states, observations=None, policies=(), max_states=MAX_STATES):
    if not isinstance(candidate_states, (list, tuple)):
        raise ReasoningError("candidate_states must be a collection")
    if not isinstance(policies, (list, tuple)):
        raise ReasoningError("policies must be a collection")
    if len(candidate_states) > max_states:
        return {"schema":"BeliefReconciliation.v1","status":"belief_truncated","persistent_reasoning_mutated":False}
    observations = observations or {}
    positive = {_ground(v) for v in observations.get("positive", [])}
    negative = {_ground(v) for v in observations.get("negative", [])}
    if positive & negative:
        raise ReasoningError("observation cannot be both positive and negative")
    survivors=[]
    for state in candidate_states:
        facts={_ground(v) for v in state}
        if positive.issubset(facts) and not (negative & facts):
            survivors.append(frozenset(facts))
    if not survivors:
        return {"schema":"BeliefReconciliation.v1","status":"unreconcilable","survivors":[],"persistent_reasoning_mutated":False}
    if len(policies) > MAX_POLICIES:
        raise ReasoningError("too many policies")
    coverage={}
    for index, policy in enumerate(policies):
        if not isinstance(policy, dict):
            raise ReasoningError("each policy must be an object")
        covered=[]
        for state_index, state in enumerate(survivors):
            result=synthesize(sorted(state), policy.get("goal_facts", []), policy.get("actions", []),
                              policy.get("invariants", []), max_depth=policy.get("max_depth",8),
                              max_nodes=policy.get("max_nodes",2000))
            if result.get("status")=="found": covered.append(state_index)
        coverage[str(policy.get("id", "policy-{}".format(index)))] = covered
    all_indices=set(range(len(survivors)))
    universal=[pid for pid, covered in coverage.items() if set(covered)==all_indices]
    if universal:
        status="reconciled"
        selected=universal[0]
    elif all_indices and set().union(*(set(v) for v in coverage.values()))==all_indices:
        status="guarded_handoff"
        selected=None
    else:
        status="ambiguous"
        selected=None
    return {"schema":"BeliefReconciliation.v1","status":status,
            "survivor_count":len(survivors),"survivor_indexes":list(range(len(survivors))),
            "coverage":coverage,"selected_policy":selected,
            "observations":{"positive":sorted(positive),"negative":sorted(negative)},
            "persistent_reasoning_mutated":False}
