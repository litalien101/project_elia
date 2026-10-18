"""Deterministic consensus for externally collected source-review responses."""
import re

from .reasoning import ReasoningError, parse_atom, show_atom

MAX_EXCERPT_LENGTH = 12000
MAX_REVIEWERS = 32
MAX_QUOTE_LENGTH = 1000
MAX_REASON_LENGTH = 2000
MIN_PROVIDER_FAMILIES = 3
IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@/-]{0,127}$")
VERDICTS = {"SUPPORTS", "CONTRADICTS", "NEITHER", "UNCLEAR"}


class EvidenceReviewError(ReasoningError):
    """Invalid bounded evidence-review package."""


def _bounded_text(value, label, limit, required=True):
    if not isinstance(value, str):
        raise EvidenceReviewError(label + " must be text.")
    value = value.strip()
    if (required and not value) or len(value) > limit or any(ord(c) < 32 and c not in "\n\r\t" for c in value):
        raise EvidenceReviewError("{} must contain {} to {} printable characters.".format(
            label, 1 if required else 0, limit))
    return value


def adjudicate_evidence(payload):
    """Select a tentative claim only when every frozen-roster AI supports it."""
    if not isinstance(payload, dict):
        raise EvidenceReviewError("Review input must be a JSON object.")
    claim = show_atom(parse_atom(payload.get("claim"), allow_variables=False))
    query = show_atom(parse_atom(payload.get("query")))
    source_id = _bounded_text(payload.get("source_id"), "Source ID", 200)
    excerpt = _bounded_text(payload.get("excerpt"), "Source excerpt", MAX_EXCERPT_LENGTH)
    roster = payload.get("reviewers")
    responses = payload.get("responses")
    if not isinstance(roster, list) or not 1 <= len(roster) <= MAX_REVIEWERS:
        raise EvidenceReviewError("Reviewer roster must contain 1 to {} reviewers.".format(MAX_REVIEWERS))
    if not isinstance(responses, list) or len(responses) > MAX_REVIEWERS:
        raise EvidenceReviewError("Review responses must be an array of at most {} entries.".format(MAX_REVIEWERS))

    expected = {}
    for row in roster:
        if not isinstance(row, dict):
            raise EvidenceReviewError("Each reviewer roster entry must be an object.")
        reviewer_id = row.get("id")
        family = row.get("family")
        if not isinstance(reviewer_id, str) or not IDENTIFIER.fullmatch(reviewer_id):
            raise EvidenceReviewError("Reviewer IDs must be stable short identifiers.")
        if not isinstance(family, str) or not IDENTIFIER.fullmatch(family):
            raise EvidenceReviewError("Provider family IDs must be stable short identifiers.")
        if reviewer_id in expected:
            raise EvidenceReviewError("Reviewer roster contains a duplicate ID.")
        expected[reviewer_id] = family

    normalized = []
    response_ids = set()
    duplicate_ids = set()
    for row in responses:
        if not isinstance(row, dict):
            raise EvidenceReviewError("Each review response must be an object.")
        reviewer_id = row.get("reviewer_id")
        if not isinstance(reviewer_id, str) or reviewer_id not in expected:
            normalized.append({"reviewer_id": str(reviewer_id)[:128], "verdict": "UNCLEAR",
                               "valid": False, "issue": "reviewer-not-in-frozen-roster"})
            continue
        if reviewer_id in response_ids:
            duplicate_ids.add(reviewer_id)
        response_ids.add(reviewer_id)
        raw_verdict = row.get("verdict")
        verdict = raw_verdict.strip().upper() if isinstance(raw_verdict, str) else ""
        verdict_valid = verdict in VERDICTS
        if not verdict_valid:
            verdict = "UNCLEAR"
        quote = row.get("quote", "")
        if not isinstance(quote, str) or len(quote) > MAX_QUOTE_LENGTH:
            quote = ""
        quote = quote.strip()
        quote_valid = verdict not in ("SUPPORTS", "CONTRADICTS") or bool(quote and quote in excerpt)
        issues = []
        if reviewer_id in duplicate_ids:
            issues.append("duplicate-reviewer-response")
        if not verdict_valid:
            issues.append("invalid-verdict")
        if not quote_valid:
            issues.append("quote-not-an-exact-source-substring")
        valid = not issues
        if not valid and verdict in ("SUPPORTS", "CONTRADICTS"):
            verdict = "UNCLEAR"
        reason = row.get("reason", "")
        if not isinstance(reason, str):
            reason = ""
        reason = reason.strip()[:MAX_REASON_LENGTH]
        normalized.append({"reviewer_id": reviewer_id, "provider_family": expected[reviewer_id],
                           "verdict": verdict, "quote": quote, "quote_valid": quote_valid,
                           "valid": valid, "issues": issues, "reason": reason})

    if duplicate_ids:
        for row in normalized:
            if row.get("reviewer_id") in duplicate_ids:
                row["valid"] = False
                if "duplicate-reviewer-response" not in row.get("issues", []):
                    row.setdefault("issues", []).append("duplicate-reviewer-response")
                if row.get("verdict") in ("SUPPORTS", "CONTRADICTS"):
                    row["verdict"] = "UNCLEAR"

    missing = sorted(set(expected) - response_ids)
    valid_contradictions = [row for row in normalized
                            if row.get("valid") and row.get("verdict") == "CONTRADICTS"]
    family_count = len(set(expected.values()))
    if valid_contradictions:
        status = "disputed"
        interpretation = "At least one rostered AI supplied an exact quote it judged contradictory; no claim was selected."
    elif missing:
        status = "incomplete"
        interpretation = "Some reviewers in the frozen roster have not replied; no claim was selected."
    elif family_count < MIN_PROVIDER_FAMILIES:
        status = "abstain"
        interpretation = "Too few provider families reviewed the source to select even a tentative candidate."
    elif len(normalized) != len(expected) or any(not row.get("valid") or row.get("verdict") != "SUPPORTS"
                                                   for row in normalized):
        status = "abstain"
        interpretation = "Reviews were not unanimous valid support; no claim was selected."
    else:
        status = "candidate"
        interpretation = ("Every reviewer in the frozen roster supplied an exact quote and supported the claim. "
                          "This is an AI-selected unverified candidate, not an established fact.")

    return {"status": status, "claim": claim, "query": query, "source_id": source_id,
            "reviewer_count": len(expected), "response_count": len(responses),
            "provider_family_count": family_count, "minimum_provider_families": MIN_PROVIDER_FAMILIES,
            "missing_reviewers": missing, "reviews": normalized,
            "selected_for_hypothesis": status == "candidate",
            "persistent_knowledge_changed": False, "interpretation": interpretation,
            "limits": "Exact quote validation checks source membership, not entailment or truth. AI agreement may be correlated or wrong. Selected claims remain temporary hypotheses; this command does not add facts or detect logical contradictions."}
