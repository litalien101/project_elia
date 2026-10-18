"""Independent, bounded structural validation of a saved reasoning trace.

This module is pure: it does not open databases, run inference, or persist output.
"""
import hashlib
import json
import re

_NAME = re.compile(r"^(?:[a-z][a-z0-9_]*|[A-Z][A-Za-z0-9_]*|[0-9]+)$")
_PREDICATE = re.compile(r"^[a-z][a-z0-9_]*$")
_SYNTHETIC_QUERY = "may_present_proposal(wave_gesture)"
_MAX_INPUT_BYTES = 256 * 1024
_MAX_PROOF_NODES = 100
_MAX_DEPTH = 32


class _InvalidProof(ValueError):
    pass


def _atom(text, variables=True):
    if (not isinstance(text, str) or len(text) > 300 or text.count("(") != 1
            or not text.endswith(")")):
        raise _InvalidProof("invalid_atom")
    predicate, raw = text[:-1].split("(", 1)
    if not _PREDICATE.fullmatch(predicate):
        raise _InvalidProof("invalid_predicate")
    terms = tuple(raw.split(",")) if raw else ()
    if len(terms) > 8 or any(not _NAME.fullmatch(term) for term in terms):
        raise _InvalidProof("invalid_term")
    if not variables and any(term[0].isupper() for term in terms):
        raise _InvalidProof("ungrounded_atom")
    return predicate, terms


def _show(atom):
    return "{}({})".format(atom[0], ",".join(atom[1]))


def _rule(text):
    if not isinstance(text, str) or len(text) > 1200 or text.count("->") != 1:
        raise _InvalidProof("invalid_rule")
    left, right = (part.strip() for part in text.split("->"))
    body = tuple(_atom(part.strip()) for part in left.split("&"))
    head = _atom(right)
    if not body or len(body) > 6:
        raise _InvalidProof("invalid_rule_body")
    body_vars = {t for a in body for t in a[1] if t[0].isupper()}
    head_vars = {t for t in head[1] if t[0].isupper()}
    if not head_vars.issubset(body_vars):
        raise _InvalidProof("unsafe_rule_head")
    return body, head


def _unify(pattern, ground, bindings):
    if pattern[0] != ground[0] or len(pattern[1]) != len(ground[1]):
        raise _InvalidProof("predicate_or_arity_mismatch")
    result = dict(bindings)
    for wanted, actual in zip(pattern[1], ground[1]):
        if wanted[0].isupper():
            if wanted in result and result[wanted] != actual:
                raise _InvalidProof("variable_binding_mismatch")
            result[wanted] = actual
        elif wanted != actual:
            raise _InvalidProof("constant_mismatch")
    return result


def _ground(atom, bindings):
    if any(term[0].isupper() and term not in bindings for term in atom[1]):
        raise _InvalidProof("unbound_rule_variable")
    return atom[0], tuple(bindings.get(term, term) for term in atom[1])


def _canonical_digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    if len(raw) > _MAX_INPUT_BYTES:
        raise _InvalidProof("input_too_large")
    return hashlib.sha256(raw).hexdigest()


def check_reasoning_trace(trace):
    """Return a transient ProofCheck.v1 result bound to this exact input object."""
    try:
        input_digest = _canonical_digest(trace)
        if not isinstance(trace, dict):
            raise _InvalidProof("trace_must_be_object")
        if (trace.get("schema") != "ReasoningTrace.v1" or trace.get("status") != "recorded"
                or trace.get("outcome") != "proved" or trace.get("demo") is not True):
            raise _InvalidProof("unsupported_trace_state")
        query_text = trace.get("query")
        if query_text != _SYNTHETIC_QUERY:
            raise _InvalidProof("outside_synthetic_demo_scope")
        query = _atom(query_text, variables=False)
        if trace.get("queryHash") != hashlib.sha256(query_text.encode()).hexdigest():
            raise _InvalidProof("query_hash_mismatch")
        facts = trace.get("facts")
        if not isinstance(facts, list) or not 1 <= len(facts) <= 32:
            raise _InvalidProof("invalid_fact_list")
        facts_by_id = {}
        for fact in facts:
            if not isinstance(fact, dict):
                raise _InvalidProof("invalid_fact_record")
            fact_id, statement = fact.get("id"), fact.get("atom")
            parsed = _atom(statement, variables=False)
            if not isinstance(fact_id, str) or not fact_id or fact_id in facts_by_id:
                raise _InvalidProof("invalid_fact_id")
            if fact.get("atomHash") != hashlib.sha256(statement.encode()).hexdigest():
                raise _InvalidProof("fact_hash_mismatch")
            facts_by_id[fact_id] = parsed

        budget = [0]

        def visit(node, expected, bindings, depth):
            budget[0] += 1
            if budget[0] > _MAX_PROOF_NODES or depth > _MAX_DEPTH:
                raise _InvalidProof("proof_limit_exceeded")
            if not isinstance(node, dict) or _atom(node.get("statement"), variables=False) != expected:
                raise _InvalidProof("proof_statement_mismatch")
            kind = node.get("type")
            if kind == "fact":
                evidence = node.get("evidence")
                count = node.get("evidence_count")
                if (not isinstance(evidence, list) or not evidence or len(evidence) > 5
                        or not isinstance(count, int) or isinstance(count, bool) or count != len(evidence)
                        or node.get("evidence_truncated") is not False):
                    raise _InvalidProof("fact_evidence_incomplete")
                fingerprint = hashlib.sha256(json.dumps(
                    evidence, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()).hexdigest()
                if node.get("evidence_fingerprint") != fingerprint:
                    raise _InvalidProof("evidence_fingerprint_mismatch")
                for item in evidence:
                    if not isinstance(item, dict):
                        raise _InvalidProof("invalid_fact_evidence")
                    fact_id = item.get("id")
                    if facts_by_id.get(fact_id) != expected:
                        raise _InvalidProof("fact_evidence_does_not_match")
                return
            if kind != "inference":
                raise _InvalidProof("unsupported_proof_node")
            body, head = _rule(node.get("rule"))
            head_bindings = _unify(head, expected, bindings)
            children = node.get("because")
            if not isinstance(children, list) or len(children) != len(body):
                raise _InvalidProof("premise_count_mismatch")
            current = head_bindings
            child_atoms = []
            for child in children:
                child_statement = child.get("statement") if isinstance(child, dict) else None
                parsed_child = _atom(child_statement, variables=False)
                current = _unify(body[len(child_atoms)], parsed_child, current)
                child_atoms.append(parsed_child)
            for pattern, child, actual in zip(body, children, child_atoms):
                visit(child, actual, current, depth + 1)

        proof = trace.get("proof")
        if not isinstance(proof, dict) or proof.get("type") != "inference":
            raise _InvalidProof("root_is_not_inference")
        trace_rule = trace.get("rule")
        if not isinstance(trace_rule, dict) or trace_rule.get("text") != proof.get("rule"):
            raise _InvalidProof("root_rule_mismatch")
        visit(proof, query, {}, 0)
        return {
            "schema": "ProofCheck.v1",
            "status": "verified_derivation",
            "inputSha256": input_digest,
            "checks": ["trace_scope", "query_hash", "fact_hashes", "fact_evidence", "rule_bindings", "proof_tree"],
            "limitations": "Checks that this saved synthetic proof follows its displayed facts and rule. It does not verify premise truth, source authenticity, safety enforcement, or real-world actions.",
        }
    except (_InvalidProof, TypeError, ValueError, RecursionError) as exc:
        try:
            digest = _canonical_digest(trace)
        except (TypeError, ValueError, RecursionError):
            digest = None
        return {
            "schema": "ProofCheck.v1",
            "status": "rejected_or_incomplete",
            "failureCode": str(exc) if isinstance(exc, _InvalidProof) else "malformed_input",
            "inputSha256": digest,
            "checks": [],
            "limitations": "The artifact could not be fully validated within the checker's supported schema and bounds; no conclusion about the real-world claim follows.",
        }
