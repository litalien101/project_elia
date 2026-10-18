"""Bounded proof-support fragility analysis for ELIA conclusions."""
from elia.reasoning import ReasoningError

MAX_CANDIDATES = 16


def _episodes_from_proof(proof):
    found = set()
    if not isinstance(proof, dict):
        return found
    episode_id = proof.get("episode_id")
    if isinstance(episode_id, str) and episode_id:
        found.add(episode_id)
    for evidence in proof.get("evidence", []):
        if isinstance(evidence, dict) and isinstance(evidence.get("episode_id"), str):
            found.add(evidence["episode_id"])
    for child in proof.get("because", []):
        found.update(_episodes_from_proof(child))
    return found


def _answer_keys(report):
    return {answer.get("conclusion") for answer in report.get("answers", [])
            if isinstance(answer, dict) and isinstance(answer.get("conclusion"), str)}


def analyze(store, query, max_answers=20, max_candidates=MAX_CANDIDATES):
    """Classify source episodes as critical, redundant, conditional, or unknown."""
    if store is None or not hasattr(store, "ask") or not hasattr(store, "sources"):
        raise ReasoningError("support sensitivity requires a reasoning store")
    if not isinstance(max_answers, int) or not 1 <= max_answers <= 100:
        raise ReasoningError("max_answers must be between 1 and 100")
    if not isinstance(max_candidates, int) or not 1 <= max_candidates <= MAX_CANDIDATES:
        raise ReasoningError("max_candidates must be between 1 and {}".format(MAX_CANDIDATES))
    baseline = store.ask(query, max_answers=max_answers, rule_scope="relevant")
    baseline_keys = _answer_keys(baseline)
    if baseline.get("status") != "proved" or not baseline.get("search_complete") or baseline.get("answers_truncated"):
        return {"schema": "SupportSensitivity.v1", "status": "unknown", "query": query,
                "baseline_status": baseline.get("status"), "baseline_answers": sorted(baseline_keys),
                "evaluations": [], "reason": "baseline_incomplete_or_unproved"}
    candidate_ids = set()
    for answer in baseline.get("answers", []):
        candidate_ids.update(_episodes_from_proof(answer.get("proof")))
    all_candidate_count = len(candidate_ids)
    candidate_ids = sorted(candidate_ids)[:max_candidates]
    labels = {row["id"]: row.get("label") for row in store.sources()}
    evaluations = []
    for episode_id in candidate_ids:
        masked = store.ask(query, max_answers=max_answers,
                           withheld_episode_ids=[episode_id], rule_scope="relevant")
        remaining = _answer_keys(masked)
        if not masked.get("search_complete") or masked.get("answers_truncated"):
            classification = "unknown"
        elif not remaining:
            classification = "critical"
        elif remaining == baseline_keys:
            classification = "redundant"
        else:
            classification = "conditional"
        evaluations.append({"episode_id": episode_id, "label": labels.get(episode_id),
                            "classification": classification,
                            "remaining_answers": sorted(remaining),
                            "masked_status": masked.get("status")})
    return {"schema": "SupportSensitivity.v1", "status": "complete", "query": query,
            "baseline_status": baseline.get("status"), "baseline_answers": sorted(baseline_keys),
            "candidate_count": len(candidate_ids), "evaluated_candidates": len(evaluations),
            "bounded": all_candidate_count > len(candidate_ids), "evaluations": evaluations}
