"""Run ELIA's synthetic baseline for implemented deterministic components."""
import argparse
import json
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

from elia.math_tutor import MathTutorError, solve
from elia.store import MemoryStore


KINDS = {"retrieval", "correction", "forget", "math", "math_reject"}


def load_cases(path):
    cases = []
    seen_ids = set()
    with open(path, "r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                case = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError("Invalid JSON on line {}".format(line_number)) from exc
            if not isinstance(case, dict) or case.get("schema_version") != 1:
                raise ValueError("Line {} must be a schema_version 1 object.".format(line_number))
            case_id = case.get("id")
            if not isinstance(case_id, str) or not case_id or case_id in seen_ids:
                raise ValueError("Line {} has a missing or duplicate ID.".format(line_number))
            if case.get("kind") not in KINDS:
                raise ValueError("Line {} has an unknown case kind.".format(line_number))
            seen_ids.add(case_id)
            cases.append(case)
    if not cases:
        raise ValueError("Benchmark contains no cases.")
    return cases


def _run_retrieval(case, scratch):
    notes = case.get("notes")
    expected = case.get("expected_keys")
    query = case.get("query")
    limit = case.get("k", 5)
    if not isinstance(notes, list) or not notes:
        raise ValueError("Retrieval case {} needs notes.".format(case["id"]))
    if not isinstance(expected, list) or not expected:
        raise ValueError("Retrieval case {} needs expected keys.".format(case["id"]))
    keys = [note.get("key") for note in notes if isinstance(note, dict)]
    if len(keys) != len(notes) or len(set(keys)) != len(keys) or not set(expected) <= set(keys):
        raise ValueError("Retrieval case {} has invalid note keys.".format(case["id"]))
    if not isinstance(query, str) or not isinstance(limit, int) or not 1 <= limit <= 100:
        raise ValueError("Retrieval case {} has invalid query or top-k.".format(case["id"]))

    store = MemoryStore(scratch / case["id"])
    try:
        memory_ids = {}
        for note in notes:
            text = note.get("text")
            if not isinstance(text, str) or not text:
                raise ValueError("Retrieval note text must be nonempty.")
            memory_ids[note["key"]] = store.remember(text, scope="benchmark")
        rows = store.search(query, scope="benchmark", limit=limit)
        key_by_id = {memory_id: key for key, memory_id in memory_ids.items()}
        ranked_keys = [key_by_id[row["id"]] for row in rows if row["id"] in key_by_id]
        hits = len(set(expected).intersection(ranked_keys))
        first_rank = next(
            (index + 1 for index, key in enumerate(ranked_keys) if key in expected),
            None,
        )
        return {
            "passed": set(expected) <= set(ranked_keys),
            "hits": hits,
            "expected": len(expected),
            "reciprocal_rank": 0.0 if first_rank is None else 1.0 / first_rank,
        }
    finally:
        store.close()


def _run_correction(case, scratch):
    store = MemoryStore(scratch / case["id"])
    try:
        memory_id = store.remember(case["original"], scope="benchmark")
        store.correct(memory_id, case["corrected"])
        old_rows = store.search(case["before_query"], scope="benchmark", limit=10)
        new_rows = store.search(case["after_query"], scope="benchmark", limit=10)
        history = store.explain(memory_id)["history"]
        old_value_gone = all(row["id"] != memory_id for row in old_rows)
        corrected_value_found = any(row["id"] == memory_id for row in new_rows)
        return {"passed": old_value_gone and corrected_value_found and len(history) == 1}
    finally:
        store.close()


def _run_forget(case, scratch):
    store = MemoryStore(scratch / case["id"])
    try:
        memory_id = store.remember(case["note"], scope="benchmark")
        deleted = store.forget(memory_id)
        results = store.search(case["query"], scope="benchmark", limit=10)
        return {"passed": deleted and all(row["id"] != memory_id for row in results)}
    finally:
        store.close()


def _run_one(case, scratch):
    kind = case["kind"]
    if kind == "retrieval":
        return _run_retrieval(case, scratch)
    if kind == "correction":
        return _run_correction(case, scratch)
    if kind == "forget":
        return _run_forget(case, scratch)
    if kind == "math":
        try:
            output = solve(case["problem"])
        except MathTutorError:
            return {"passed": False}
        return {"passed": case["expected_text"] in output}
    try:
        solve(case["problem"])
    except MathTutorError as exc:
        expected = case.get("expected_error_contains", "")
        return {"passed": not expected or expected in str(exc)}
    return {"passed": False}


def run(cases):
    results = []
    with tempfile.TemporaryDirectory(prefix="elia-benchmark-") as temporary:
        scratch = Path(temporary)
        for case in cases:
            results.append({
                "id": case["id"],
                "kind": case["kind"],
                **_run_one(case, scratch),
            })

    groups = defaultdict(lambda: {"cases": 0, "passed": 0})
    retrieval_expected = 0
    retrieval_hits = 0
    reciprocal_ranks = []
    for result in results:
        group = groups[result["kind"]]
        group["cases"] += 1
        group["passed"] += int(result["passed"])
        if result["kind"] == "retrieval":
            retrieval_expected += result["expected"]
            retrieval_hits += result["hits"]
            reciprocal_ranks.append(result["reciprocal_rank"])
    for group in groups.values():
        group["accuracy"] = round(group["passed"] / float(group["cases"]), 4)

    passed = sum(int(result["passed"]) for result in results)
    return {
        "benchmark": "elia.synthetic-baseline",
        "schema_version": 1,
        "scope": "deterministic memory and math only; not general language understanding",
        "total_cases": len(results),
        "passed": passed,
        "accuracy": round(passed / float(len(results)), 4),
        "by_kind": dict(sorted(groups.items())),
        "retrieval": {
            "recall_at_k": round(retrieval_hits / float(retrieval_expected), 4)
            if retrieval_expected else None,
            "mean_reciprocal_rank": round(sum(reciprocal_ranks) / float(len(reciprocal_ranks)), 4)
            if reciprocal_ranks else None,
        },
        "cases": results,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", default=str(Path(__file__).with_name("cases.jsonl")))
    args = parser.parse_args(argv)
    try:
        report = run(load_cases(args.cases))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print("elia benchmark: {}".format(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] == report["total_cases"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
