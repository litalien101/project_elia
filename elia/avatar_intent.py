"""Proof-carrying, fail-closed intent envelopes for a 3D avatar client."""
from elia.reasoning import ReasoningError, parse_atom, show_atom

MAX_TRANSITIONS = 32
MAX_FACTS = 128
_ALLOWED = {"verified", "guarded_handoff", "reconciled"}

def _ground(v): return show_atom(parse_atom(v, allow_variables=False))

def compile_intent(intent, animation, reasoning_status, preconditions=(), known_facts=(), allowed_transitions=(), current_state="idle", safe_state="idle"):
    if not isinstance(intent, str) or not intent: raise ReasoningError("intent must be non-empty")
    if not isinstance(animation, str) or not animation: raise ReasoningError("animation must be non-empty")
    if not isinstance(reasoning_status, str): raise ReasoningError("reasoning_status must be a string")
    pre = {_ground(v) for v in preconditions}; known = {_ground(v) for v in known_facts}
    transitions = sorted(set(str(v) for v in allowed_transitions))
    if len(pre | known) > MAX_FACTS or len(transitions) > MAX_TRANSITIONS: raise ReasoningError("avatar intent bound exceeded")
    if reasoning_status not in _ALLOWED:
        action = "safe_stop"; reason = "reasoning_not_certified"
    elif animation not in transitions or current_state not in transitions:
        action = "safe_stop"; reason = "transition_not_allowed"
    elif not pre.issubset(known):
        action = "request_observation"; reason = "preconditions_unknown"
    else:
        action = "animate"; reason = "verified_intent"
    return {"schema":"AvatarIntent.v1","intent":intent,"animation":animation,
            "current_state":current_state,"safe_state":safe_state,"action":action,
            "reason":reason,"reasoning_status":reasoning_status,
            "preconditions":sorted(pre),"known_facts":sorted(known),
            "allowed_transitions":transitions,"execute":action=="animate",
            "persistent_reasoning_mutated":False}
