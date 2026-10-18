"""Run ELIA's isolated synthetic reasoning and source-audit benchmark."""
import argparse
import json
import re
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

from elia.reasoning import ReasoningError, ReasoningStore, parse_atom, parse_rule, show_atom
from elia.review import adjudicate_evidence


KINDS = {"query", "audit", "proof_cap", "what_if", "review_consensus", "index_scale", "join_selectivity", "answer_cap"}
CASE_ID = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def load_cases(path):
    cases = []
    seen = set()
    with open(path, "r", encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                case = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError("Invalid JSON on line {}".format(number)) from exc
            if not isinstance(case, dict) or case.get("schema_version") != 1:
                raise ValueError("Line {} must be a schema_version 1 object.".format(number))
            case_id = case.get("id")
            if not isinstance(case_id, str) or not CASE_ID.fullmatch(case_id) or case_id in seen:
                raise ValueError("Line {} has an invalid or duplicate ID.".format(number))
            if case.get("kind") not in KINDS:
                raise ValueError("Line {} has an unknown case kind.".format(number))
            if not isinstance(case.get("query"), str):
                raise ValueError("Line {} needs a query.".format(number))
            if case["kind"] != "proof_cap":
                if not isinstance(case.get("facts", []), list) or not isinstance(case.get("rules", []), list):
                    raise ValueError("Line {} facts and rules must be arrays.".format(number))
            seen.add(case_id)
            cases.append(case)
    if not cases:
        raise ValueError("Benchmark contains no cases.")
    return cases


def _check(checks, condition, description):
    if not condition:
        raise ValueError("check failed: " + description)
    checks.append(description)


def _build_store(case, home):
    store = ReasoningStore(home)
    episodes = {}
    for kind in ("facts", "rules"):
        for item in case.get(kind, []):
            if not isinstance(item, dict):
                raise ValueError("{} entries must be objects.".format(kind))
            episode_label = item.get("episode")
            source = item.get("source")
            if not isinstance(episode_label, str) or not episode_label:
                raise ValueError("{} entries need an episode label.".format(kind))
            if not isinstance(source, str) or not source:
                raise ValueError("{} entries need a source label.".format(kind))
            if episode_label not in episodes:
                episodes[episode_label] = store.add_source(episode_label)
            if kind == "facts":
                store.add_fact(item.get("atom"), source, episodes[episode_label])
            else:
                store.add_rule(item.get("rule"), source, episodes[episode_label])
    return store


def _unify(pattern, ground, bindings):
    if pattern[0] != ground[0] or len(pattern[1]) != len(ground[1]):
        return False
    for wanted, actual in zip(pattern[1], ground[1]):
        if wanted and wanted[0].isupper():
            if wanted in bindings and bindings[wanted] != actual:
                return False
            bindings[wanted] = actual
        elif wanted != actual:
            return False
    return True


def _verify_proof(proof, facts, rules, counts, depth=0, assumptions=None):
    if depth > 100 or not isinstance(proof, dict):
        raise ValueError("proof tree is malformed or exceeds 100 levels.")
    kind = proof.get("type")
    statement = show_atom(parse_atom(proof.get("statement"), allow_variables=False))
    if kind == "hypothesis":
        if (assumptions is None or statement not in assumptions
                or proof.get("assumption") != statement or proof.get("persistent") is not False):
            raise ValueError("hypothesis proof is not an explicitly supplied temporary assumption.")
        counts["hypothesis_nodes"] += 1
        return
    if kind == "fact":
        evidence = proof.get("evidence")
        if not isinstance(evidence, list) or not evidence:
            raise ValueError("fact proof has no evidence.")
        for item in evidence:
            stored = facts.get(item.get("id"))
            if (stored is None or stored["atom"] != statement
                    or stored["episode_id"] != item.get("episode_id")
                    or stored["source"] != item.get("source")):
                raise ValueError("fact evidence does not match the synthetic store.")
        if proof.get("evidence_count", 0) < len(evidence):
            raise ValueError("fact evidence count is inconsistent.")
        counts["fact_nodes"] += 1
        return
    if kind != "inference":
        raise ValueError("proof contains an unsupported node type.")

    stored_rule = rules.get(proof.get("id"))
    if (stored_rule is None or stored_rule["rule_text"] != proof.get("rule")
            or stored_rule["source"] != proof.get("source")
            or stored_rule["episode_id"] != proof.get("episode_id")):
        raise ValueError("inference provenance does not match the synthetic rule store.")
    body, head = parse_rule(stored_rule["rule_text"])
    children = proof.get("because")
    if not isinstance(children, list) or len(children) != len(body):
        raise ValueError("inference premises do not match the stored rule.")
    bindings = {}
    for pattern, child in zip(body, children):
        ground_child = parse_atom(child.get("statement"), allow_variables=False)
        if not _unify(pattern, ground_child, bindings):
            raise ValueError("reported premise does not satisfy the stored rule body.")
        _verify_proof(child, facts, rules, counts, depth + 1, assumptions)
    if not _unify(head, parse_atom(statement, allow_variables=False), bindings):
        raise ValueError("reported conclusion does not follow from the stored rule.")
    counts["rule_nodes"] += 1


def _canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def _make_proof_cap_case(case, store):
    count = case.get("path_count")
    if not isinstance(count, int) or not 11 <= count <= 32:
        raise ValueError("proof_cap path_count must be between 11 and 32.")
    for number in range(count):
        label = "path_{:02d}".format(number)
        episode = store.add_source(label)
        store.add_fact("route_{:02d}(item)".format(number), label + " fact", episode)
        store.add_rule("route_{:02d}(X) -> answer(X)".format(number), label + " rule", episode)


def _make_join_selectivity_case(case, store):
    episode = store.add_source("synthetic selective-join workload")
    for number in range(1000):
        store.add_fact("wide(item{})".format(number), "synthetic broad relation", episode)
    for number in range(10):
        store.add_fact("narrow(item{})".format(number), "synthetic narrow relation", episode)
    store.add_fact("marker(item7)", "synthetic selective marker", episode)
    store.add_rule("wide(X)&narrow(X)&marker(X) -> result(X)",
                   "synthetic selective-join rule", episode)


def _make_index_scale_case(case, store):
    fact_count = case.get("irrelevant_facts")
    rule_count = case.get("decoy_rules")
    if not isinstance(fact_count, int) or not 2000 <= fact_count <= 4000:
        raise ValueError("index_scale irrelevant_facts must be between 2,000 and 4,000.")
    if not isinstance(rule_count, int) or not 30 <= rule_count <= 60:
        raise ValueError("index_scale decoy_rules must be between 30 and 60.")
    episode = store.add_source("synthetic predicate-index workload")
    for number in range(fact_count):
        store.add_fact("noise{}(item)".format(number), "synthetic irrelevant fact", episode)
    for number in range(rule_count):
        store.add_rule("missing{}(X) -> unused{}(X)".format(number, number),
                       "synthetic irrelevant rule", episode)
    # Ensure the valid target rule follows all decoys in the deterministic DB ordering.
    time.sleep(1.05)
    store.add_fact("target(dana)", "synthetic target fact", episode)
    store.add_rule("target(X) -> eligible(X)", "synthetic target rule", episode)


def _run_case(case, scratch):
    checks = []
    store = None
    try:
        if case["kind"] in ("proof_cap", "index_scale", "join_selectivity"):
            store = ReasoningStore(scratch / case["id"])
            if case["kind"] == "proof_cap":
                _make_proof_cap_case(case, store)
            elif case["kind"] == "index_scale":
                _make_index_scale_case(case, store)
            else:
                _make_join_selectivity_case(case, store)
        else:
            store = _build_store(case, scratch / case["id"])
        facts = {row["id"]: row for row in store.facts()}
        rules = {row["id"]: row for row in store.rules()}
        store_counts = (len(facts), len(rules), len(store.sources()))
        if case["kind"] == "join_selectivity":
            report = store.ask(case["query"])
            expected = case.get("expected", {})
            for key, value in expected.items():
                observed = report
                for part in key.split("."):
                    observed = observed[part]
                _check(checks, observed == value, "{} is {}".format(key, value))
            if case.get("verify_provenance"):
                counts = {"fact_nodes": 0, "rule_nodes": 0}
                for answer in report["answers"]:
                    _verify_proof(answer["proof"], facts, rules, counts)
                _check(checks, counts["fact_nodes"] == 3 and counts["rule_nodes"] == 1,
                       "selective join preserves all premise provenance")
            if case.get("expect_unchanged_store"):
                unchanged = store_counts == (len(store.facts()), len(store.rules()), len(store.sources()))
                _check(checks, unchanged, "selective join leaves persistent records unchanged")
            return {"passed": True, "checks": checks, "status": report["status"]}

        if case["kind"] == "index_scale":
            report = store.ask(case["query"])
            expected = case.get("expected", {})
            for key, value in expected.items():
                observed = report
                for part in key.split("."):
                    observed = observed[part]
                _check(checks, observed == value, "{} is {}".format(key, value))
            if case.get("verify_provenance"):
                counts = {"fact_nodes": 0, "rule_nodes": 0}
                for answer in report["answers"]:
                    _verify_proof(answer["proof"], facts, rules, counts)
                _check(checks, bool(report["answers"]) and counts["fact_nodes"] > 0
                       and counts["rule_nodes"] > 0,
                       "indexed query preserves stored fact/rule proof provenance")
            if case.get("expect_unchanged_store"):
                unchanged = store_counts == (len(store.facts()), len(store.rules()), len(store.sources()))
                _check(checks, unchanged, "indexed reasoning leaves persistent records unchanged")
            return {"passed": True, "checks": checks, "status": report["status"]}

        if case["kind"] == "review_consensus":
            report = adjudicate_evidence(case["review_payload"])
            if report["selected_for_hypothesis"]:
                report["what_if"] = store.what_if(report["query"], [report["claim"]])
            else:
                report["what_if"] = None
            expected = case.get("expected", {})
            for key, value in expected.items():
                if key == "what_if.status":
                    observed = report["what_if"]["status"] if report["what_if"] else None
                else:
                    observed = report
                    for part in key.split("."):
                        observed = observed[part]
                _check(checks, observed == value, "{} is {}".format(key, value))
            if report["what_if"]:
                counts = {"hypothesis_nodes": 0, "fact_nodes": 0, "rule_nodes": 0}
                assumptions = {report["claim"]}
                for answer in report["what_if"]["conditional_answers"]:
                    _verify_proof(answer["proof"], facts, rules, counts, assumptions=assumptions)
                _check(checks, bool(report["what_if"]["conditional_answers"]),
                       "unanimous AI candidate creates only a conditional what-if proof")
            if case.get("expect_unchanged_store"):
                unchanged = store_counts == (len(store.facts()), len(store.rules()), len(store.sources()))
                _check(checks, unchanged and report["persistent_knowledge_changed"] is False,
                       "AI review adjudication and what-if leave persistent records unchanged")
            return {"passed": True, "checks": checks, "status": report["status"]}

        if case["kind"] == "what_if":
            report = store.what_if(case["query"], case.get("assumptions"))
            expected = case.get("expected", {})
            counts = {"hypothesis_nodes": 0, "fact_nodes": 0, "rule_nodes": 0}
            assumptions = set(report["assumptions"])
            for answer in report["conditional_answers"]:
                _verify_proof(answer["proof"], facts, rules, counts, assumptions=assumptions)
            for key, value in expected.items():
                if key == "conditional_answer_count":
                    observed = len(report["conditional_answers"])
                elif key == "hypothesis_node_count":
                    observed = counts["hypothesis_nodes"]
                else:
                    observed = report
                    for part in key.split("."):
                        observed = observed[part]
                _check(checks, observed == value, "{} is {}".format(key, value))
            if case.get("expect_unchanged_store"):
                unchanged = store_counts == (len(store.facts()), len(store.rules()), len(store.sources()))
                _check(checks, unchanged and report["persistent_knowledge_changed"] is False,
                       "what-if leaves persistent facts, rules, and source episodes unchanged")
            return {"passed": True, "checks": checks, "status": report["status"]}

        if case["kind"] == "query":
            result = store.ask(case["query"], max_answers=case.get("max_answers", 20))
            expected_status = case.get("expected_status")
            _check(checks, result["status"] == expected_status,
                   "query status is {}".format(expected_status))
            if "expected_bindings" in case:
                actual = sorted(_canonical(row["bindings"]) for row in result["answers"])
                expected = sorted(_canonical(row) for row in case["expected_bindings"])
                _check(checks, actual == expected, "answer bindings match")
            if expected_status == "unknown":
                _check(checks, not result["answers"], "no proof was found")
                _check(checks, "unknown" in result["interpretation"].lower()
                       and "not false" in result["interpretation"].lower(),
                       "unknown is not presented as false")
            if case.get("verify_provenance"):
                counts = {"fact_nodes": 0, "rule_nodes": 0}
                for answer in result["answers"]:
                    if answer["proof"].get("statement") != answer["conclusion"]:
                        raise ValueError("answer conclusion does not match its proof root.")
                    _verify_proof(answer["proof"], facts, rules, counts)
                _check(checks, bool(result["answers"]) and counts["fact_nodes"] > 0,
                       "proof provenance references stored evidence")
                if case.get("expect_rule_provenance"):
                    _check(checks, counts["rule_nodes"] > 0,
                           "proof provenance validates stored inference rules")
            return {"passed": True, "checks": checks, "status": result["status"]}

        options = case.get("audit", {})
        report = store.audit_resilience(
            case["query"],
            max_sources=options.get("max_sources", 32),
            max_evaluations=options.get("max_evaluations", 128),
            max_combination_size=options.get("max_combination_size", 2),
        )
        expected = case.get("expected", {})
        for key, value in expected.items():
            if key == "alternative_proof_count":
                observed = len(report["alternative_surviving_proofs"])
            else:
                observed = report
                for part in key.split("."):
                    observed = observed[part]
            _check(checks, observed == value, "{} is {}".format(key, value))
        if case.get("expect_unchanged_store"):
            unchanged = store_counts == (len(store.facts()), len(store.rules()), len(store.sources()))
            _check(checks, unchanged and report["persistent_knowledge_changed"] is False,
                   "audit leaves persistent facts, rules, and source episodes unchanged")
        return {"passed": True, "checks": checks, "status": report["status"]}
    finally:
        if store is not None:
            store.close()


def run(cases):
    results = []
    with tempfile.TemporaryDirectory(prefix="elia-reasoning-benchmark-") as temporary:
        scratch = Path(temporary)
        for case in cases:
            try:
                outcome = _run_case(case, scratch)
            except (ReasoningError, OSError, ValueError, KeyError, TypeError) as exc:
                outcome = {"passed": False, "error": str(exc)}
            results.append({"id": case["id"], "kind": case["kind"], **outcome})

    groups = defaultdict(lambda: {"cases": 0, "passed": 0})
    for result in results:
        group = groups[result["kind"]]
        group["cases"] += 1
        group["passed"] += int(result["passed"])
    for group in groups.values():
        group["accuracy"] = round(group["passed"] / float(group["cases"]), 4)
    passed = sum(int(result["passed"]) for result in results)
    return {
        "benchmark": "elia.synthetic-reasoning",
        "schema_version": 1,
        "scope": "explicit synthetic Horn-rule correctness, proof provenance, and bounded audit reporting; no natural-language understanding",
        "total_cases": len(results),
        "passed": passed,
        "accuracy": round(passed / float(len(results)), 4),
        "by_kind": dict(sorted(groups.items())),
        "cases": results,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default=str(Path(__file__).with_name("reasoning_cases.jsonl")))
    args = parser.parse_args(argv)
    try:
        report = run(load_cases(args.cases))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("elia reasoning benchmark: {}".format(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] == report["total_cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
