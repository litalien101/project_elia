# Ephemeral, bounded affect appraisal used by ELIA's cognitive loop.
import math
import time

AFFECT_SCHEMA = "AffectState.v1"
BASELINE = {"valence": 0.0, "arousal": 0.18, "curiosity": 0.22,
            "concern": 0.04, "confidence": 0.5}
HALF_LIFE_SECONDS = 15 * 60
MAX_TURN_DELTA = 0.2


def _number(value, low, high, default):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return default
    value = float(value)
    if not math.isfinite(value):
        return default
    return max(low, min(high, value))


def initial_affect_state(now=None):
    now = time.time() if now is None else float(now)
    return {"schema": AFFECT_SCHEMA, **BASELINE,
            "updated_at": now, "basis": "initial"}


def decay_affect_state(state, now=None):
    now = time.time() if now is None else float(now)
    if not isinstance(state, dict) or state.get("schema") != AFFECT_SCHEMA:
        return initial_affect_state(now)
    last = _number(state.get("updated_at"), 0.0, now, now)
    elapsed = max(0.0, min(now - last, 30 * 24 * 60 * 60))
    factor = math.pow(0.5, elapsed / HALF_LIFE_SECONDS)
    result = {"schema": AFFECT_SCHEMA, "updated_at": now}
    for name, baseline in BASELINE.items():
        low = -1.0 if name == "valence" else 0.0
        value = _number(state.get(name), low, 1.0, baseline)
        result[name] = baseline + (value - baseline) * factor
    basis = state.get("basis", "decay")
    result["basis"] = basis[:40] if isinstance(basis, str) else "decay"
    return result


def update_affect_state(state, appraisal, evidence_quote, latest_user, now=None):
    now = time.time() if now is None else float(now)
    result = decay_affect_state(state, now)
    if (not isinstance(appraisal, dict) or not isinstance(evidence_quote, str)
            or len(evidence_quote.strip()) < 3 or not isinstance(latest_user, str)
            or evidence_quote not in latest_user):
        return result
    progress = _number(appraisal.get("goal_progress"), -1.0, 1.0, 0.0)
    novelty = _number(appraisal.get("novelty"), 0.0, 1.0, 0.0)
    unresolved = _number(appraisal.get("unresolved"), 0.0, 1.0, 0.0)
    risk = _number(appraisal.get("risk_or_distress"), 0.0, 1.0, 0.0)
    confidence = _number(appraisal.get("interpretation_confidence"), 0.0, 1.0, 0.5)
    deltas = {
        "valence": progress * 0.18,
        "arousal": max(novelty, risk) * 0.14 - 0.025,
        "curiosity": novelty * 0.14 + unresolved * 0.10 - 0.035,
        "concern": risk * 0.18 - 0.025,
        "confidence": (confidence - 0.5) * 0.14,
    }
    for name, delta in deltas.items():
        if name != "confidence":
            delta *= confidence
        delta = _number(delta, -MAX_TURN_DELTA, MAX_TURN_DELTA, 0.0)
        low = -1.0 if name == "valence" else 0.0
        result[name] = max(low, min(1.0, result[name] + delta))
    if risk >= 0.55:
        result["basis"] = "risk_or_distress"
    elif progress >= 0.35:
        result["basis"] = "goal_progress"
    elif progress <= -0.35:
        result["basis"] = "goal_obstacle"
    elif novelty >= 0.4 or unresolved >= 0.4:
        result["basis"] = "novelty_or_open_question"
    else:
        result["basis"] = "weak_appraisal"
    result["updated_at"] = now
    return result
