"""Command-line interface for ELIA's explicit-note memory kernel."""

import argparse
import getpass
import json
import os
import sqlite3
import sys
import uuid
from pathlib import Path

from .math_tutor import MathTutorError, solve
from .capabilities import self_description
from .store import MemoryStore, StoreError, validate_export
from .workbench import Workbench, WorkbenchError, render as render_work_item
from .reasoning import ReasoningError, ReasoningStore
from .review import EvidenceReviewError, adjudicate_evidence
from .cognitive import CognitiveEngine
from .inference_plan import InferencePlanner
from .repository_map import RepositoryMapper, read_bundle, select_paths


def default_home():
    configured = os.environ.get("ELIA_HOME")
    if configured:
        return Path(configured).expanduser()
    return Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "elia"


def _read_export(path):
    try:
        if Path(path).expanduser().stat().st_size > 100 * 1024 * 1024:
            raise StoreError("Export is larger than the 100 MiB safety limit.")
        with open(path, "r", encoding="utf-8") as stream:
            payload = json.load(stream)
    except StoreError:
        raise
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise StoreError("Could not read ELIA export: {}".format(exc)) from exc
    return payload


def _note_text(text, prompt):
    if text is None:
        if not sys.stdin.isatty():
            raise StoreError("Note text is required in non-interactive mode; use - to read standard input.")
        return getpass.getpass(prompt)
    if text == "-":
        return sys.stdin.read()
    return text


def _search_text(query):
    if query == "-":
        return sys.stdin.read()
    return query


def _write_new_private_file(path, payload):
    path = Path(path).expanduser()
    parent = path.parent if str(path.parent) else Path(".")
    if not parent.is_dir():
        raise StoreError("Export directory does not exist; create a private directory first.")
    if parent.stat().st_mode & 0o022:
        raise StoreError("Export directory is group/other writable; choose a private directory.")
    temporary = path.with_name(".{}-{}.tmp".format(path.name, uuid.uuid4().hex))
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    old_umask = os.umask(0o077)
    try:
        fd = os.open(str(temporary), flags, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        # A hard link publishes the completed file atomically and fails if the
        # destination already exists, including when another process races us.
        os.link(str(temporary), str(path), follow_symlinks=False)
        directory_fd = os.open(str(parent), os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
        temporary.unlink()
    except FileExistsError as exc:
        raise StoreError("Export destination already exists; choose a new path to avoid overwriting data.") from exc
    except OSError as exc:
        raise StoreError("Could not create export file: {}".format(exc)) from exc
    finally:
        os.umask(old_umask)
        try:
            temporary.unlink()
        except OSError:
            pass
    return path


def make_parser():
    parser = argparse.ArgumentParser(prog="elia", description="Private, local-first memory notes.")
    parser.add_argument("--home", help="private ELIA data directory (defaults to ELIA_HOME or XDG data directory)")
    commands = parser.add_subparsers(dest="command", required=True)

    remember = commands.add_parser("remember", help="save a source-linked note")
    remember.add_argument("text", nargs="?", help="omit to enter the note without terminal echo; use - to read stdin")
    remember.add_argument("--scope", default="personal")
    remember.add_argument("--tag", action="append", default=[])

    search = commands.add_parser("search", help="search saved notes")
    search.add_argument("query", help="search text, or - to read from stdin")
    search.add_argument("--scope")
    search.add_argument("--limit", type=int, default=10)

    explain = commands.add_parser("explain", help="show a note and its source/correction history")
    explain.add_argument("memory_id")

    correct = commands.add_parser("correct", help="replace a note while retaining its source history")
    correct.add_argument("memory_id")
    correct.add_argument("text", nargs="?", help="omit to enter replacement without terminal echo; use - to read stdin")

    forget = commands.add_parser("forget", help="permanently delete a note and its source history")
    forget.add_argument("memory_id")
    forget.add_argument("--yes", action="store_true", help="confirm deletion without an interactive prompt")

    export = commands.add_parser("export", help="export all notes and provenance to JSON")
    export.add_argument("--out", help="new file to create with owner-only permissions; otherwise print JSON")

    preview = commands.add_parser("import", help="inspect an export without changing the store")
    preview.add_argument("path")
    preview.add_argument("--preview", action="store_true", required=True)

    restore = commands.add_parser("restore", help="restore an export into an empty store")
    restore.add_argument("path")
    restore.add_argument("--yes", action="store_true", help="confirm restore into this empty store")

    about = commands.add_parser("about", help="show ELIA current capabilities and limits")

    think = commands.add_parser("think", help="reason offline using math, local rules, or saved evidence")
    think.add_argument("question", help="question text, or - to read up to 4,001 characters from stdin")

    infer_plan = commands.add_parser("infer-plan", help="show the bounded route before optional model inference")
    infer_plan.add_argument("question", help="question text, or - to read up to 4,001 characters from stdin")
    infer_plan.add_argument("--repo-root", help="absolute repository root to map for codebase questions")
    infer_plan.add_argument("--repo-path", action="append", default=None, help="explicit relative source path to include; repeat as needed")

    repo_map = commands.add_parser("repo-map", help="build a fast, read-only metadata map of an explicit repository")
    repo_map.add_argument("root", help="absolute repository root")
    repo_map.add_argument("--max-files", type=int, default=20000)

    repo_select = commands.add_parser("repo-select", help="rank safe source paths for a repository question")
    repo_select.add_argument("root", help="absolute repository root")
    repo_select.add_argument("question", help="question to use for metadata-only ranking")
    repo_select.add_argument("--max-paths", type=int, default=8)

    repo_bundle = commands.add_parser("repo-bundle", help="read an explicit bounded UTF-8 source bundle")
    repo_bundle.add_argument("root", help="absolute repository root")
    repo_bundle.add_argument("--path", action="append", required=True, help="relative source path; repeat as needed")

    reasoning = commands.add_parser("reason", help="derive and explain conclusions from local facts and rules")
    reason_commands = reasoning.add_subparsers(dest="reason_command", required=True)
    source_add = reason_commands.add_parser("add-source", help="create a source episode to group related evidence")
    source_add.add_argument("label", help="short human-readable description of the evidence episode")
    reason_commands.add_parser("sources", help="list source episodes and linked evidence counts")
    fact_add = reason_commands.add_parser("add-fact", help="add one explicit ground fact")
    fact_add.add_argument("atom", help="predicate(constants), or - to read up to 301 characters from stdin")
    fact_add.add_argument("--source", required=True, help="short description of where this fact came from")
    fact_add.add_argument("--episode", help="existing source episode UUID for grouping related evidence")
    rule_add = reason_commands.add_parser("add-rule", help="add a Horn rule")
    rule_add.add_argument("rule", help="conditions -> conclusion; join conditions with &")
    rule_add.add_argument("--source", required=True, help="short description of why this rule applies")
    rule_add.add_argument("--episode", help="existing source episode UUID for grouping related evidence")
    reason_commands.add_parser("facts", help="list explicitly stored facts")
    reason_commands.add_parser("rules", help="list stored inference rules")
    ask = reason_commands.add_parser("ask", help="query facts and derive conclusions with proof traces")
    ask.add_argument("query", help="predicate(constants,Variables)")
    ask.add_argument("--limit", type=int, default=20)
    ask.add_argument("--diagnostics", action="store_true", help="include the bounded read-only query plan")
    gaps = reason_commands.add_parser("gaps", help="explain bounded missing-fact paths for a ground query")
    gaps.add_argument("query", help="ground predicate(constants) query; no variables")
    investigate = reason_commands.add_parser("investigate", help="find local evidence leads for bounded proof gaps")
    investigate.add_argument("query", help="ground predicate(constants) query; no variables")
    what_if = reason_commands.add_parser("what-if", help="test up to eight temporary ground assumptions")
    what_if.add_argument("query", help="predicate(constants,Variables) query")
    what_if.add_argument("--assume", action="append", required=True,
                         help="temporary ground fact; repeat at most eight times")
    reason_commands.add_parser("review", help="adjudicate a frozen-roster AI source-review JSON package from stdin")
    resilience = reason_commands.add_parser("resilience", help="audit whether source omissions remove query support")
    resilience.add_argument("query", help="predicate(constants,Variables)")
    resilience.add_argument("--max-sources", type=int, default=32)
    resilience.add_argument("--max-evaluations", type=int, default=128)
    resilience.add_argument("--max-combination-size", type=int, choices=(1, 2), default=2)
    fact_remove = reason_commands.add_parser("remove-fact", help="remove one explicitly stored fact")
    fact_remove.add_argument("fact_id")
    fact_remove.add_argument("--yes", action="store_true", required=True)
    rule_remove = reason_commands.add_parser("remove-rule", help="remove one inference rule")
    rule_remove.add_argument("rule_id")
    rule_remove.add_argument("--yes", action="store_true", required=True)

    work = commands.add_parser("work", help="create and supervise model-assisted work plans")
    work_commands = work.add_subparsers(dest="work_command", required=True)
    create = work_commands.add_parser("create", help="record a bounded work request")
    create.add_argument("--kind", choices=("review", "organize", "research", "implement"), required=True)
    create.add_argument("--goal", required=True)
    create.add_argument("--scope", default="")
    create.add_argument("--context", default="")
    work_commands.add_parser("providers", help="list configured model profile names")
    listing = work_commands.add_parser("list", help="list recent work requests")
    listing.add_argument("--limit", type=int, default=30)
    show = work_commands.add_parser("show", help="show one request and its plan/review")
    show.add_argument("work_id")
    plan = work_commands.add_parser("plan", help="send a request to planner and reviewer models")
    plan.add_argument("work_id")
    plan.add_argument("--planner", required=True)
    plan.add_argument("--reviewer", required=True)
    plan.add_argument("--send-to-models", action="store_true", required=True,
                      help="confirm sending this work item and its context to both configured model endpoints")
    approve = work_commands.add_parser("approve", help="record owner approval of a reviewed proposal")
    approve.add_argument("work_id")
    approve.add_argument("--note", default="")
    reject = work_commands.add_parser("reject", help="reject a reviewed proposal")
    reject.add_argument("work_id")
    reject.add_argument("--note", default="")

    math = commands.add_parser("solve", help="work through arithmetic or a simple linear equation")
    math.add_argument(
        "problem", help="quoted expression/equation (use -- if it starts with '-'), or - to read from stdin")
    return parser


def _print_search(rows):
    if not rows:
        print("No matching memories.")
        return
    for row in rows:
        tags = json.loads(row["tags_json"])
        print("{} | {} | {} | {}".format(
            row["id"], row["scope"], row["updated_at"], json.dumps(row["body"], ensure_ascii=False)))
        if tags:
            print("  tags: {}".format(", ".join(tags)))
        print("  source event: {} (source-linked content; not independently verified)".format(row["source_event_id"]))


def _print_explanation(details):
    memory = details["memory"]
    print("Memory: {}".format(memory["id"]))
    print("Scope: {}".format(memory["scope"]))
    print("Review state: {} (content not independently verified)".format(memory["review_state"]))
    print("Current text: {}".format(json.dumps(memory["body"], ensure_ascii=False)))
    print("Current source: {} {} {} sha256:{}".format(
        details["current_source"]["id"], details["current_source"]["kind"],
        details["current_source"]["recorded_at"], details["current_source"]["content_sha256"]))
    if details["history"]:
        print("Correction history:")
        for event in details["history"]:
            print("  revision {}: {} {} source {} sha256:{}".format(
                event["revision"], event["recorded_at"], event["kind"],
                event["source_event_id"], event["content_sha256"]))
            print("    prior text: {}".format(json.dumps(event["content"], ensure_ascii=False)))
    else:
        print("Correction history: none")


def run(args):
    if args.command == "solve":
        problem = args.problem
        if problem == "-":
            try:
                problem = sys.stdin.read(258)
            except UnicodeError as exc:
                raise MathTutorError("Standard input must be valid UTF-8 text.") from exc
            if problem.endswith("\r\n"):
                problem = problem[:-2]
            elif problem.endswith(("\n", "\r")):
                problem = problem[:-1]
        print(solve(problem))
        return 0
    if args.command == "about":
        print(self_description())
        return 0
    if args.command == "import":
        payload = _read_export(args.path)
        memories = validate_export(payload)
        source_count = sum(len(item["sources"]) for item in memories)
        print("Preview only: {} memories, {} source records. The store was not changed.".format(
            len(memories), source_count))
        return 0

    home = args.home or default_home()
    if args.command == "think":
        question = sys.stdin.read(4001) if args.question == "-" else args.question
        if len(question) > 4000:
            raise StoreError("Question cannot exceed 4,000 characters.")
        result = CognitiveEngine(home).think(question)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command == "infer-plan":
        question = sys.stdin.read(4001) if args.question == "-" else args.question
        if len(question) > 4000:
            raise StoreError("Question cannot exceed 4,000 characters.")
        result = InferencePlanner(home).build(question, repo_root=args.repo_root, repo_paths=args.repo_path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command == "repo-map":
        result = RepositoryMapper(args.root, max_files=args.max_files).build()
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command == "repo-select":
        mapped = RepositoryMapper(args.root).build()
        result = select_paths(mapped, args.question, max_paths=args.max_paths)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command == "repo-bundle":
        result = read_bundle(args.root, args.path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    if args.command == "reason":
        return run_reasoning(args, home)
    if args.command == "work":
        return run_work(args, home)
    store = MemoryStore(home)
    try:
        if args.command == "remember":
            memory_id = store.remember(_note_text(args.text, "Memory note (input hidden): "), args.scope, args.tag)
            print("Saved source-linked note. Memory ID: {}".format(memory_id))
        elif args.command == "search":
            _print_search(store.search(_search_text(args.query), args.scope, args.limit))
        elif args.command == "explain":
            _print_explanation(store.explain(args.memory_id))
        elif args.command == "correct":
            event_id = store.correct(args.memory_id, _note_text(args.text, "Corrected note (input hidden): "))
            print("Corrected memory; prior source retained. New source event: {}".format(event_id))
        elif args.command == "forget":
            if not args.yes:
                if not sys.stdin.isatty():
                    raise StoreError("Deletion needs confirmation; rerun with --yes.")
                answer = input("Remove this memory and its source history from the active store? Existing exports/backups stay unchanged. [y/N] ")
                if answer.strip().lower() not in ("y", "yes"):
                    print("Cancelled.")
                    return 0
            if store.forget(args.memory_id):
                print("Memory and its source history removed from the active store. Existing exports/backups were not changed.")
            else:
                raise StoreError("No memory found with ID {}.".format(args.memory_id))
        elif args.command == "export":
            payload = store.export_data()
            if args.out:
                path = _write_new_private_file(args.out, payload)
                print("Exported {} memories to {} (owner-only file; existing files are never overwritten).".format(
                    len(payload["memories"]), path))
            else:
                json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
                sys.stdout.write("\n")
        elif args.command == "restore":
            payload = _read_export(args.path)
            preview = validate_export(payload)
            if not args.yes:
                if not sys.stdin.isatty():
                    raise StoreError("Restore needs confirmation; rerun with --yes.")
                answer = input("Restore {} memories into this empty store? [y/N] ".format(len(preview)))
                if answer.strip().lower() not in ("y", "yes"):
                    print("Cancelled.")
                    return 0
            restored, sources = store.restore(payload)
            print("Restored {} memories and {} source records.".format(restored, sources))
        return 0
    finally:
        store.close()


def run_reasoning(args, home):
    if args.reason_command == "investigate":
        result = CognitiveEngine(home).investigate(args.query)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    engine = ReasoningStore(home)
    try:
        if args.reason_command == "add-source":
            source_id = engine.add_source(args.label)
            print("Created source episode {}. Link facts and rules with --episode {}.".format(source_id, source_id))
        elif args.reason_command == "sources":
            print(json.dumps(engine.sources(), ensure_ascii=False, indent=2))
        elif args.reason_command == "add-fact":
            atom = sys.stdin.read(301) if args.atom == "-" else args.atom
            if len(atom) > 300:
                raise ReasoningError("Fact atom cannot exceed 300 characters.")
            fact_id, episode_id = engine.add_fact(atom.strip(), args.source, args.episode)
            print("Saved fact {} in source episode {}. Use `elia reason ask` to derive conclusions.".format(fact_id, episode_id))
        elif args.reason_command == "add-rule":
            rule_id, episode_id = engine.add_rule(args.rule, args.source, args.episode)
            print("Saved rule {} in source episode {}.".format(rule_id, episode_id))
        elif args.reason_command == "facts":
            print(json.dumps(engine.facts(), ensure_ascii=False, indent=2))
        elif args.reason_command == "rules":
            print(json.dumps(engine.rules(), ensure_ascii=False, indent=2))
        elif args.reason_command == "ask":
            result = engine.ask(args.query, args.limit, diagnostics=args.diagnostics)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.reason_command == "gaps":
            result = engine.explain_gaps(args.query)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.reason_command == "what-if":
            result = engine.what_if(args.query, args.assume)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.reason_command == "review":
            raw = sys.stdin.read(200001)
            if len(raw) > 200000:
                raise EvidenceReviewError("Review package exceeds the 200,000-character input limit.")
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise EvidenceReviewError("Review package must be valid JSON: {}".format(exc.msg)) from None
            result = adjudicate_evidence(payload)
            if result["selected_for_hypothesis"]:
                result["what_if"] = engine.what_if(result["query"], [result["claim"]])
            else:
                result["what_if"] = None
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.reason_command == "resilience":
            result = engine.audit_resilience(args.query, args.max_sources,
                                             args.max_evaluations, args.max_combination_size)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        elif args.reason_command == "remove-fact":
            engine.remove_fact(args.fact_id)
            print("Removed fact. Derived conclusions will be recomputed without it.")
        elif args.reason_command == "remove-rule":
            engine.remove_rule(args.rule_id)
            print("Removed rule. Derived conclusions will be recomputed without it.")
        return 0
    finally:
        engine.close()


def run_work(args, home):
    workbench = Workbench(home)
    try:
        if args.work_command == "create":
            item_id = workbench.create(args.kind, args.goal, args.scope, args.context)
            print("Created draft work item: {}".format(item_id))
            print("No files were read or changed. Use `elia work plan` to request model proposals.")
        elif args.work_command == "providers":
            print("\n".join(workbench.profile_names()) or "No model profiles configured.")
        elif args.work_command == "list":
            for item in workbench.list(args.limit):
                print("{} | {} | {} | {} | {}".format(item["id"], item["state"], item["kind"], item["created_at"], item["goal"]))
        elif args.work_command == "show":
            print(json.dumps(render_work_item(workbench.get(args.work_id)), ensure_ascii=False, indent=2))
        elif args.work_command == "plan":
            plan, review = workbench.plan(args.work_id, args.planner, args.reviewer)
            print(json.dumps({"proposal": plan, "independent_review": review,
                              "state": "reviewed", "automatic_actions": False}, ensure_ascii=False, indent=2))
        elif args.work_command == "approve":
            workbench.decide(args.work_id, "approved", args.note)
            print("Owner approval recorded. ELIA did not apply the plan.")
        elif args.work_command == "reject":
            workbench.decide(args.work_id, "rejected", args.note)
            print("Proposal rejected. ELIA did not apply the plan.")
        return 0
    finally:
        workbench.close()


def main(argv=None):
    parser = make_parser()
    args = parser.parse_args(argv)
    try:
        return run(args)
    except ValueError as exc:
        print("elia: {}".format(exc), file=sys.stderr)
        return 2
    except MathTutorError as exc:
        print("elia: {}".format(exc), file=sys.stderr)
        return 2
    except ReasoningError as exc:
        print("elia: {}".format(exc), file=sys.stderr)
        return 2
    except WorkbenchError as exc:
        print("elia: {}".format(exc), file=sys.stderr)
        return 2
    except StoreError as exc:
        print("elia: {}".format(exc), file=sys.stderr)
        return 2
    except (OSError, sqlite3.Error) as exc:
        print("elia: local storage operation failed: {}".format(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
