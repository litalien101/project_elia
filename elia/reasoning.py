"""Offline, provenance-preserving Horn-rule inference and resilience audits."""
import hashlib
import itertools
import json
import os
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path

MAX_FACTS = 5000
MAX_RULES = 200
MAX_ROUNDS = 40
MAX_MATCHES = 100000
MAX_AUDIT_SOURCES = 32
MAX_AUDIT_EVALUATIONS = 528
MAX_ALTERNATIVE_PROOFS = 10
MAX_PROOF_NODES = 100
MAX_FACT_EVIDENCE_IN_PROOF = 5
MAX_GAP_DEPTH = 12
MAX_GAP_EXPANSIONS = 1000
MAX_GAP_PLANS = 32
MAX_HYPOTHETICAL_FACTS = 8
TERM = re.compile(r"^(?:[a-z][a-z0-9_]*|[A-Z][A-Za-z0-9_]*|[0-9]+)$")
PREDICATE = re.compile(r"^[a-z][a-z0-9_]*$")


class ReasoningError(Exception):
    """Invalid local reasoning data or bounded inference failure."""


def _now():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def parse_atom(text, allow_variables=True):
    if not isinstance(text, str) or len(text) > 300 or text.count("(") != 1 or not text.endswith(")"):
        raise ReasoningError("Use predicate(term,term), with no spaces inside the atom.")
    predicate, raw = text[:-1].split("(", 1)
    if not PREDICATE.fullmatch(predicate):
        raise ReasoningError("Predicate names must be lowercase letters, digits, or underscores and start with a letter.")
    terms = tuple(part.strip() for part in raw.split(",")) if raw else ()
    if len(terms) > 8 or any(not TERM.fullmatch(term) for term in terms):
        raise ReasoningError("Terms must be simple identifiers or numbers; maximum arity is 8.")
    if not allow_variables and any(term[0].isupper() for term in terms):
        raise ReasoningError("Facts must be ground: variables are allowed only in rules and queries.")
    return predicate, terms


def show_atom(atom):
    predicate, terms = atom
    return "{}({})".format(predicate, ",".join(terms))


def parse_rule(text):
    if not isinstance(text, str) or len(text) > 1200 or text.count("->") != 1:
        raise ReasoningError("Rule syntax: atom(X) & atom(Y) -> conclusion(X,Y).")
    left, right = (part.strip() for part in text.split("->"))
    body = tuple(parse_atom(part.strip()) for part in left.split("&"))
    head = parse_atom(right)
    if not body or len(body) > 6:
        raise ReasoningError("A rule must have 1 to 6 conditions.")
    body_vars = {term for atom in body for term in atom[1] if term[0].isupper()}
    head_vars = {term for term in head[1] if term[0].isupper()}
    if not head_vars.issubset(body_vars):
        raise ReasoningError("Every variable in a rule conclusion must appear in its conditions.")
    return body, head


def _match(pattern, fact, bindings):
    if pattern[0] != fact[0] or len(pattern[1]) != len(fact[1]):
        return None
    result = dict(bindings)
    for wanted, actual in zip(pattern[1], fact[1]):
        if wanted[0].isupper():
            if wanted in result and result[wanted] != actual:
                return None
            result[wanted] = actual
        elif wanted != actual:
            return None
    return result


def _instantiate(atom, bindings):
    predicate, terms = atom
    return predicate, tuple(bindings[term] if term[0].isupper() else term for term in terms)


def _binding_key(bindings):
    return json.dumps(sorted(bindings.items()), ensure_ascii=True, separators=(",", ":"))


class ReasoningStore:
    def __init__(self, home):
        root = Path(home).expanduser()
        if root.is_symlink():
            raise ReasoningError("ELIA data directory cannot be a symbolic link.")
        root.mkdir(mode=0o700, parents=True, exist_ok=True)
        if root.stat().st_mode & 0o077:
            raise ReasoningError("ELIA data directory must be private to its owner.")
        self.path = root / "reasoning.sqlite3"
        if self.path.is_symlink() or (self.path.exists() and not self.path.is_file()):
            raise ReasoningError("Reasoning database must be a regular file.")
        existed = self.path.exists()
        if existed and self.path.stat().st_mode & 0o077:
            raise ReasoningError("Reasoning database must be owner-only.")
        old_mask = os.umask(0o077)
        try:
            self.db = sqlite3.connect(str(self.path), timeout=10)
        finally:
            os.umask(old_mask)
        if not existed:
            self.path.chmod(0o600)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA busy_timeout=10000")
        self.db.execute("PRAGMA secure_delete=ON")
        self.db.execute("PRAGMA foreign_keys=ON")
        self._initialize_schema()

    def _initialize_schema(self):
        """Create the source-episode schema or atomically migrate legacy rows."""
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute("""CREATE TABLE IF NOT EXISTS source_episodes (
                id TEXT PRIMARY KEY, label TEXT NOT NULL, created_at TEXT NOT NULL)""")
            self._ensure_evidence_table("facts", """CREATE TABLE {table} (
                id TEXT PRIMARY KEY, atom TEXT NOT NULL, source TEXT NOT NULL,
                episode_id TEXT NOT NULL REFERENCES source_episodes(id), created_at TEXT NOT NULL)""")
            self._ensure_evidence_table("rules", """CREATE TABLE {table} (
                id TEXT PRIMARY KEY, rule_text TEXT NOT NULL, body_json TEXT NOT NULL,
                head_json TEXT NOT NULL, source TEXT NOT NULL,
                episode_id TEXT NOT NULL REFERENCES source_episodes(id), created_at TEXT NOT NULL)""")
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise

    def _ensure_evidence_table(self, name, create_sql):
        exists = self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()
        if not exists:
            self.db.execute(create_sql.format(table=name))
            return
        columns = {row["name"] for row in self.db.execute("PRAGMA table_info({})".format(name))}
        if "episode_id" in columns:
            return
        expected = ({"id", "atom", "source", "created_at"} if name == "facts" else
                    {"id", "rule_text", "body_json", "head_json", "source", "created_at"})
        if columns != expected:
            raise ReasoningError("Unexpected {} schema; migration was not applied.".format(name))
        # Preserve legacy rows exactly. Each old free-form source label becomes
        # its own episode: matching labels alone do not prove common origin.
        legacy_rows = [dict(row) for row in self.db.execute("SELECT * FROM {}".format(name))]
        temporary = name + "_episode_migration"
        leftover = self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (temporary,)).fetchone()
        if leftover:
            raise ReasoningError("A prior {} migration table exists; it was preserved for review.".format(name))
        self.db.execute(create_sql.format(table=temporary))
        for row in legacy_rows:
            episode_id = str(uuid.uuid4())
            self.db.execute("INSERT INTO source_episodes VALUES (?,?,?)",
                            (episode_id, row["source"], row["created_at"]))
            if name == "facts":
                self.db.execute("INSERT INTO {} VALUES (?,?,?,?,?)".format(temporary),
                                (row["id"], row["atom"], row["source"], episode_id, row["created_at"]))
            else:
                self.db.execute("INSERT INTO {} VALUES (?,?,?,?,?,?,?)".format(temporary),
                                (row["id"], row["rule_text"], row["body_json"], row["head_json"],
                                 row["source"], episode_id, row["created_at"]))
        self.db.execute("DROP TABLE {}".format(name))
        self.db.execute("ALTER TABLE {} RENAME TO {}".format(temporary, name))

    def close(self):
        self.db.close()

    @staticmethod
    def _short_text(value, label, limit):
        if not isinstance(value, str):
            raise ReasoningError(label + " must be text.")
        value = value.strip()
        if not value or len(value) > limit or any(ord(c) < 32 and c not in "\t" for c in value):
            raise ReasoningError("{} must contain 1 to {} printable characters.".format(label, limit))
        return value

    @staticmethod
    def _uuid(value, label):
        try:
            return str(uuid.UUID(value))
        except (ValueError, TypeError, AttributeError):
            raise ReasoningError(label + " must be a UUID.") from None

    def add_source(self, label):
        label = self._short_text(label, "Source episode label", 600)
        source_id = str(uuid.uuid4())
        self.db.execute("INSERT INTO source_episodes VALUES (?,?,?)", (source_id, label, _now()))
        self.db.commit()
        return source_id

    def sources(self):
        return [dict(row) for row in self.db.execute("""SELECT s.id,s.label,s.created_at,
            (SELECT count(*) FROM facts f WHERE f.episode_id=s.id) AS fact_count,
            (SELECT count(*) FROM rules r WHERE r.episode_id=s.id) AS rule_count
            FROM source_episodes s ORDER BY s.created_at,s.id""")]

    def _episode(self, source, episode_id):
        source = self._short_text(source, "Evidence source", 600)
        if episode_id is None:
            episode_id = str(uuid.uuid4())
            self.db.execute("INSERT INTO source_episodes VALUES (?,?,?)", (episode_id, source, _now()))
            return episode_id
        episode_id = self._uuid(episode_id, "Source episode ID")
        if self.db.execute("SELECT 1 FROM source_episodes WHERE id=?", (episode_id,)).fetchone() is None:
            raise ReasoningError("No source episode found with that ID.")
        return episode_id

    def add_fact(self, text, source, episode_id=None):
        atom = parse_atom(text, allow_variables=False)
        episode_id = self._episode(source, episode_id)
        fact_id = str(uuid.uuid4())
        try:
            self.db.execute("INSERT INTO facts VALUES (?,?,?,?,?)",
                            (fact_id, show_atom(atom), source.strip(), episode_id, _now()))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return fact_id, episode_id

    def add_rule(self, text, source, episode_id=None):
        body, head = parse_rule(text)
        source = self._short_text(source, "Rule source", 600)
        episode_id = self._episode(source, episode_id)
        rule_id = str(uuid.uuid4())
        try:
            self.db.execute("INSERT INTO rules VALUES (?,?,?,?,?,?,?)", (
                rule_id, text.strip(), json.dumps(body), json.dumps(head), source, episode_id, _now()))
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise
        return rule_id, episode_id

    def facts(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM facts ORDER BY created_at,id")]

    def rules(self):
        return [dict(row) for row in self.db.execute("SELECT * FROM rules ORDER BY created_at,id")]

    def remove_fact(self, fact_id):
        fact_id = self._uuid(fact_id, "Fact ID")
        if self.db.execute("DELETE FROM facts WHERE id=?", (fact_id,)).rowcount != 1:
            raise ReasoningError("No fact found with that ID.")
        self.db.commit()

    def remove_rule(self, rule_id):
        rule_id = self._uuid(rule_id, "Rule ID")
        if self.db.execute("DELETE FROM rules WHERE id=?", (rule_id,)).rowcount != 1:
            raise ReasoningError("No rule found with that ID.")
        self.db.commit()

    def _validated_withheld(self, episode_ids):
        result = set()
        for episode_id in episode_ids or ():
            result.add(self._uuid(episode_id, "Source episode ID"))
        return result

    def ask(self, query_text, max_answers=20, withheld_episode_ids=None, hypothetical_facts=None, diagnostics=False, rule_scope=None):
        query = parse_atom(query_text)
        if not isinstance(diagnostics, bool):
            raise ReasoningError("Diagnostics flag must be boolean.")
        if not 1 <= max_answers <= 50:
            raise ReasoningError("Maximum answers must be between 1 and 50.")
        withheld = self._validated_withheld(withheld_episode_ids)
        known = {}
        known_by_signature = {}

        def remember(atom, record):
            known[atom] = record
            signature = (atom[0], len(atom[1]))
            known_by_signature.setdefault(signature, []).append(atom)

        explicit_rows = 0
        for row in self.facts():
            if row["episode_id"] in withheld:
                continue
            explicit_rows += 1
            atom = parse_atom(row["atom"], allow_variables=False)
            evidence = {"id": row["id"], "episode_id": row["episode_id"], "source": row["source"]}
            if atom in known:
                known[atom]["evidence"].append(evidence)
            else:
                remember(atom, {"kind": "fact", "evidence": [evidence]})
        if hypothetical_facts is None:
            hypothetical_facts = ()
        if not isinstance(hypothetical_facts, (list, tuple)):
            raise ReasoningError("Hypothetical facts must be a list of ground atoms.")
        if len(hypothetical_facts) > MAX_HYPOTHETICAL_FACTS:
            raise ReasoningError("At most {} hypothetical facts can be used per what-if query.".format(
                MAX_HYPOTHETICAL_FACTS))
        for fact_text in hypothetical_facts:
            atom = parse_atom(fact_text, allow_variables=False)
            if atom not in known:
                remember(atom, {"kind": "hypothesis", "assumption": show_atom(atom)})
        if len(known) > MAX_FACTS:
            raise ReasoningError("Local rule base and temporary assumptions exceed the configured fact limit.")
        rules = []
        for row in self.rules():
            if row["episode_id"] in withheld:
                continue
            head_data = json.loads(row["head_json"])
            rules.append({"id": row["id"], "text": row["rule_text"], "source": row["source"],
                          "episode_id": row["episode_id"],
                          "body": tuple(tuple(x) for x in json.loads(row["body_json"])),
                          "head": (head_data[0], tuple(head_data[1]))})
        if explicit_rows > MAX_FACTS or len(rules) > MAX_RULES:
            raise ReasoningError("Local rule base exceeds the configured safety limit.")
        if rule_scope not in (None, "relevant"):
            raise ReasoningError("Rule scope must be omitted or 'relevant'.")
        if rule_scope == "relevant":
            needed = {(query[0], len(query[1]))}
            selected = set()
            changed = True
            while changed:
                changed = False
                for rule in rules:
                    signature = (rule["head"][0], len(rule["head"][1]))
                    if rule["id"] in selected or signature not in needed:
                        continue
                    selected.add(rule["id"])
                    before_needed = len(needed)
                    needed.update((condition[0], len(condition[1])) for condition in rule["body"])
                    changed = True
            rules = [rule for rule in rules if rule["id"] in selected]
        matches_used = 0
        rounds = 0
        complete = True
        diagnostic_rules = []
        for rounds in range(1, MAX_ROUNDS + 1):
            added = False
            for rule in rules:
                partial = [({}, [])]
                indexed_conditions = []
                for position, condition in enumerate(rule["body"]):
                    signature = (condition[0], len(condition[1]))
                    indexed_conditions.append((len(known_by_signature.get(signature, ())), position, condition))
                # Join the smallest compatible relation first. Premise order is restored below.
                ordered_conditions = sorted(indexed_conditions)
                diagnostic_rule = None
                if diagnostics:
                    diagnostic_rule = {"rule_id": rule["id"], "rule": rule["text"],
                                       "order": [position for _, position, _ in ordered_conditions],
                                       "estimated_candidates": [count for count, _, _ in ordered_conditions],
                                       "actual_candidate_attempts": []}
                    diagnostic_rules.append(diagnostic_rule)
                for _, position, condition in ordered_conditions:
                    expanded = []
                    attempts_before = matches_used
                    signature = (condition[0], len(condition[1]))
                    candidates = tuple(known_by_signature.get(signature, ()))
                    for bindings, premises in partial:
                        for known_atom in candidates:
                            matches_used += 1
                            if matches_used > MAX_MATCHES:
                                complete = False
                                break
                            merged = _match(condition, known_atom, bindings)
                            if merged is not None:
                                expanded.append((merged, premises + [(position, known_atom)]))
                        if not complete:
                            break
                    partial = expanded
                    if diagnostic_rule is not None:
                        diagnostic_rule["actual_candidate_attempts"].append(matches_used - attempts_before)
                    if not partial or not complete:
                        break
                if not complete:
                    break
                for bindings, premises in partial:
                    conclusion = _instantiate(rule["head"], bindings)
                    if any(term[0].isupper() for term in conclusion[1]) or conclusion in known:
                        continue
                    if len(known) >= MAX_FACTS:
                        complete = False
                        break
                    remember(conclusion, {"kind": "derived", "rule_id": rule["id"], "rule": rule["text"],
                                          "rule_source": rule["source"], "episode_id": rule["episode_id"],
                                          "premises": [atom for _, atom in sorted(premises)]})
                    added = True
                if not complete:
                    break
            if not complete or not added:
                break
        else:
            complete = False
        candidates = []
        seen = set()
        query_signature = (query[0], len(query[1]))
        for atom in known_by_signature.get(query_signature, ()):
            bindings = _match(query, atom, {})
            if bindings is None:
                continue
            key = _binding_key(bindings)
            if key in seen:
                continue
            seen.add(key)
            candidates.append({"bindings": bindings, "conclusion": show_atom(atom), "proof": self._proof(atom, known)})
        # Make capped answer selection independent of rule/join exploration order.
        candidates.sort(key=lambda answer: (answer["conclusion"], _binding_key(answer["bindings"])))
        answers_truncated = len(candidates) > max_answers
        found = candidates[:max_answers]
        return {"query": query_text, "status": "proved" if found else ("unknown" if complete else "incomplete"),
                "answers": found, "answers_truncated": answers_truncated,
                "derived_facts": sum(1 for record in known.values() if record["kind"] == "derived"),
                "rounds": rounds, "match_attempts": matches_used, "search_complete": complete,
                "interpretation": ("A proof was found from stored facts and rules." if found else
                                   "No proof was found. This means unknown to this rule base, not false." if complete else
                                   "Search limit reached. Result is incomplete, not false."),
                **({"diagnostics": {"rules": diagnostic_rules, "enabled": True}} if diagnostics else {})}

    @staticmethod
    def _proof_uses_hypothesis(proof):
        if proof.get("type") == "hypothesis":
            return True
        return any(ReasoningStore._proof_uses_hypothesis(child)
                   for child in proof.get("because", []))

    def what_if(self, query_text, hypothetical_facts):
        """Compare a normal query with a proof using temporary ground assumptions."""
        if not isinstance(hypothetical_facts, (list, tuple)):
            raise ReasoningError("Supply one to {} hypothetical ground facts.".format(
                MAX_HYPOTHETICAL_FACTS))
        if not 1 <= len(hypothetical_facts) <= MAX_HYPOTHETICAL_FACTS:
            raise ReasoningError("Supply one to {} hypothetical ground facts.".format(
                MAX_HYPOTHETICAL_FACTS))
        assumptions = []
        seen = set()
        for text in hypothetical_facts:
            atom = parse_atom(text, allow_variables=False)
            canonical = show_atom(atom)
            if atom not in seen:
                seen.add(atom)
                assumptions.append(canonical)

        baseline = self.ask(query_text)
        overlay = self.ask(query_text, hypothetical_facts=assumptions)
        baseline_bindings = {_binding_key(answer["bindings"]) for answer in baseline["answers"]}
        conditional_answers = [answer for answer in overlay["answers"]
                               if _binding_key(answer["bindings"]) not in baseline_bindings
                               and self._proof_uses_hypothesis(answer["proof"])]
        base_complete = baseline["search_complete"] and not baseline["answers_truncated"]
        if conditional_answers and base_complete:
            status = "conditional_proof_found"
            interpretation = "New answers follow only when the listed temporary assumptions are granted."
        elif conditional_answers:
            status = "incomplete"
            interpretation = ("A proof using the temporary assumptions was found, but the base search was incomplete "
                              "or truncated, so it cannot be confirmed as a new answer.")
        elif baseline["answers"]:
            status = "already_proved"
            interpretation = "The base knowledge already proves the available answers; no new conditional answer was found."
        elif not baseline["search_complete"] or not overlay["search_complete"]:
            status = "incomplete"
            interpretation = "The bounded search was incomplete, so no conclusion about the assumptions is safe."
        else:
            status = "no_new_proof"
            interpretation = "These assumptions did not produce a new answer from the stored rules."
        return {"query": query_text, "status": status, "assumptions": assumptions,
                "baseline": baseline, "under_assumptions": overlay,
                "conditional_answers": conditional_answers,
                "persistent_knowledge_changed": False,
                "interpretation": interpretation,
                "limits": "Assumptions are temporary and explicitly marked in proof traces. This positive Horn-rule engine has no negation or integrity constraints, so it does not detect contradictions or establish that an assumption is true."}

    def explain_gaps(self, query_text):
        """Read-only, bounded diagnosis of missing base facts for a ground query."""
        query = parse_atom(query_text, allow_variables=False)
        query_text = show_atom(query)
        baseline = self.ask(query_text, max_answers=1)
        if baseline["status"] == "proved":
            return {"query": query_text, "status": "proved",
                    "interpretation": "The current rules already prove this query.",
                    "answers": baseline["answers"], "minimal_gap_plans": [],
                    "search_complete": True, "persistent_knowledge_changed": False}
        if baseline["status"] != "unknown" or not baseline["search_complete"]:
            return {"query": query_text, "status": "incomplete",
                    "interpretation": "The existing forward search was incomplete, so no gap diagnosis is safe.",
                    "minimal_gap_plans": [], "search_complete": False,
                    "incomplete_reasons": ["baseline-search-incomplete"],
                    "persistent_knowledge_changed": False}

        fact_rows = self.facts()
        facts_by_atom = {}
        domain = set(query[1])
        for row in fact_rows:
            atom = parse_atom(row["atom"], allow_variables=False)
            domain.update(atom[1])
            facts_by_atom.setdefault(atom, []).append(
                {"id": row["id"], "episode_id": row["episode_id"], "source": row["source"]})

        rules = []
        head_predicates = set()
        body_predicates = set()
        for row in self.rules():
            body, head = parse_rule(row["rule_text"])
            head_predicates.add((head[0], len(head[1])))
            body_predicates.update((atom[0], len(atom[1])) for atom in body)
            for atom in body + (head,):
                domain.update(term for term in atom[1] if not term[0].isupper())
            rules.append({"id": row["id"], "text": row["rule_text"], "source": row["source"],
                          "episode_id": row["episode_id"], "body": body, "head": head})
        abducible_predicates = body_predicates - head_predicates
        domain = sorted(domain)
        state = {"expanded": 0, "complete": True, "reasons": set()}

        def incomplete(reason):
            state["complete"] = False
            state["reasons"].add(reason)

        def rule_ref(rule):
            return {"id": rule["id"], "rule": rule["text"], "source": rule["source"],
                    "episode_id": rule["episode_id"]}

        def evidence_ref(atom):
            rows = facts_by_atom[atom]
            return {"atom": show_atom(atom), "evidence": rows[:MAX_FACT_EVIDENCE_IN_PROOF],
                    "evidence_count": len(rows),
                    "evidence_truncated": len(rows) > MAX_FACT_EVIDENCE_IN_PROOF}

        def combine_plans(left, right):
            known = {item["atom"] for item in left["facts"]}
            return {"missing": left["missing"] | right["missing"],
                    "rules": left["rules"] + right["rules"],
                    "facts": left["facts"] + [fact for fact in right["facts"]
                                               if fact["atom"] not in known]}

        def solve_goal(goal, ancestors, depth):
            if goal in facts_by_atom:
                return [{"missing": frozenset(), "rules": [], "facts": [evidence_ref(goal)]}]
            if goal in ancestors:
                incomplete("recursive-cycle")
                return []
            if depth >= MAX_GAP_DEPTH:
                incomplete("depth-limit")
                return []
            candidates = []
            for rule in rules:
                bindings = _match(rule["head"], goal, {})
                if bindings is not None:
                    candidates.append((rule, bindings))
            if not candidates:
                if depth > 0 and (goal[0], len(goal[1])) in abducible_predicates:
                    return [{"missing": frozenset((goal,)), "rules": [], "facts": []}]
                return []

            plans = []
            for rule, initial_bindings in candidates:
                body_variables = {term for atom in rule["body"] for term in atom[1]
                                  if term[0].isupper()}
                unbound = sorted(body_variables - set(initial_bindings))
                if unbound:
                    # The finite observed domain bounds enumeration, but it may
                    # omit real constants, so all such results remain partial.
                    incomplete("open-term-domain")
                    if not domain:
                        incomplete("empty-term-domain")
                        continue
                    assignments = itertools.product(domain, repeat=len(unbound))
                else:
                    assignments = ((),)

                for values in assignments:
                    if state["expanded"] >= MAX_GAP_EXPANSIONS:
                        incomplete("expansion-limit")
                        break
                    state["expanded"] += 1
                    bindings = dict(initial_bindings)
                    bindings.update(zip(unbound, values))
                    partial = [{"missing": frozenset(), "rules": [], "facts": []}]
                    branch_supported = True
                    for condition in rule["body"]:
                        subgoal = _instantiate(condition, bindings)
                        subplans = solve_goal(subgoal, ancestors | {goal}, depth + 1)
                        if not subplans:
                            branch_supported = False
                            break
                        combined = []
                        stopped_for_cap = False
                        for prior in partial:
                            for following in subplans:
                                if len(combined) >= MAX_GAP_PLANS:
                                    incomplete("plan-limit")
                                    stopped_for_cap = True
                                    break
                                combined.append(combine_plans(prior, following))
                            if stopped_for_cap:
                                break
                        partial = combined
                    if branch_supported:
                        reference = rule_ref(rule)
                        for plan in partial:
                            if len(plans) >= MAX_GAP_PLANS:
                                incomplete("plan-limit")
                                break
                            plan["rules"] = [reference] + plan["rules"]
                            plans.append(plan)
            return plans

        plans = solve_goal(query, set(), 0)
        if not plans:
            status = "incomplete" if not state["complete"] else "no_supported_gap"
            interpretation = ("The bounded search could not finish a safe gap diagnosis."
                              if not state["complete"] else
                              "No missing base-fact path was found in the current rules. The query may need a rule, different wording, or may be false.")
            return {"query": query_text, "status": status, "interpretation": interpretation,
                    "minimal_gap_plans": [], "search_complete": state["complete"],
                    "incomplete_reasons": sorted(state["reasons"]),
                    "search": {"rule_expansions": state["expanded"],
                               "max_rule_expansions": MAX_GAP_EXPANSIONS,
                               "max_depth": MAX_GAP_DEPTH, "max_plans": MAX_GAP_PLANS},
                    "persistent_knowledge_changed": False}

        plans.sort(key=lambda plan: (len(plan["missing"]),
                                     tuple(sorted(show_atom(atom) for atom in plan["missing"])),
                                     tuple(item["id"] for item in plan["rules"]),
                                     tuple(item["atom"] for item in plan["facts"])))
        minimal = []
        minimal_sets = []
        seen_paths = set()
        for plan in plans:
            missing = plan["missing"]
            if any(existing < missing for existing in minimal_sets):
                continue
            signature = (tuple(sorted(show_atom(atom) for atom in missing)),
                         tuple(item["id"] for item in plan["rules"]),
                         tuple(item["atom"] for item in plan["facts"]))
            if signature in seen_paths:
                continue
            seen_paths.add(signature)
            minimal_sets.append(missing)
            minimal.append({"missing_facts": sorted(show_atom(atom) for atom in missing),
                            "rule_path": plan["rules"],
                            "known_fact_evidence": plan["facts"]})

        if any(not plan["missing_facts"] for plan in minimal):
            incomplete("inconsistent-forward-and-backward-search")
            minimal = [plan for plan in minimal if plan["missing_facts"]]

        if not minimal:
            return {"query": query_text, "status": "incomplete",
                    "interpretation": "The forward and backward searches disagreed; no gap is reported.",
                    "minimal_gap_plans": [], "search_complete": False,
                    "incomplete_reasons": sorted(state["reasons"]),
                    "persistent_knowledge_changed": False}

        status = "gap_found" if state["complete"] else "partial"
        return {"query": query_text, "status": status,
                "interpretation": ("These are minimal missing extensional facts along the stored rule paths; they are hypotheses to check, not established facts."
                                   if state["complete"] else
                                   "Some bounded search paths were skipped. These candidate gaps are partial, not exhaustive."),
                "minimal_gap_plans": minimal, "search_complete": state["complete"],
                "incomplete_reasons": sorted(state["reasons"]),
                "search": {"rule_expansions": state["expanded"],
                           "max_rule_expansions": MAX_GAP_EXPANSIONS,
                           "max_depth": MAX_GAP_DEPTH, "max_plans": MAX_GAP_PLANS},
                "persistent_knowledge_changed": False,
                "limits": "Only ground queries and body predicates that are never rule heads are treated as missing base facts. Body-only variables are grounded over constants already present in the query, facts, and rules; this domain is open and the result is marked partial. Missing rules, language/vocabulary mismatches, and false queries are not distinguished."}

    def _proof(self, atom, known, depth=0, budget=None):
        if budget is None:
            budget = [MAX_PROOF_NODES]
        if depth >= 40 or budget[0] <= 0:
            return {"type": "truncated", "statement": show_atom(atom), "reason": "proof-size-limit"}
        budget[0] -= 1
        record = known[atom]
        if record["kind"] == "hypothesis":
            return {"type": "hypothesis", "statement": show_atom(atom),
                    "assumption": record["assumption"], "persistent": False}
        if record["kind"] == "fact":
            evidence = record["evidence"]
            fingerprint = hashlib.sha256(json.dumps(evidence, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
            return {"type": "fact", "statement": show_atom(atom), "evidence": evidence[:MAX_FACT_EVIDENCE_IN_PROOF],
                    "evidence_count": len(evidence), "evidence_truncated": len(evidence) > MAX_FACT_EVIDENCE_IN_PROOF,
                    "evidence_fingerprint": fingerprint}
        return {"type": "inference", "id": record["rule_id"], "episode_id": record["episode_id"],
                "source": record["rule_source"], "statement": show_atom(atom), "rule": record["rule"],
                "because": [self._proof(premise, known, depth + 1, budget) for premise in record["premises"]]}

    @staticmethod
    def _has_truncated_proof(proof):
        if proof.get("type") == "truncated" or proof.get("evidence_truncated"):
            return True
        return any(ReasoningStore._has_truncated_proof(child) for child in proof.get("because", []))

    def audit_resilience(self, query_text, max_sources=32, max_evaluations=128, max_combination_size=2):
        if not 1 <= max_sources <= MAX_AUDIT_SOURCES:
            raise ReasoningError("Source limit must be between 1 and {}.".format(MAX_AUDIT_SOURCES))
        if not 1 <= max_evaluations <= MAX_AUDIT_EVALUATIONS:
            raise ReasoningError("Evaluation budget must be between 1 and {}.".format(MAX_AUDIT_EVALUATIONS))
        if max_combination_size not in (1, 2):
            raise ReasoningError("Combination size must be 1 or 2 in this audit version.")
        baseline = self.ask(query_text, max_answers=20)
        if baseline["status"] != "proved":
            return {"query": query_text, "status": "not_auditable", "baseline": baseline,
                    "candidate_source_episodes": [], "evaluations": [], "minimal_failure_sets": [],
                    "alternative_surviving_proofs": [], "coverage": {"complete": False,
                    "reason": "The baseline query has no complete supported answer."},
                    "persistent_knowledge_changed": False}
        baseline_incomplete = baseline["answers_truncated"] or not baseline["search_complete"]
        if any(self._has_truncated_proof(row["proof"]) for row in baseline["answers"]):
            baseline_incomplete = True
        used_ids = {row["episode_id"] for row in self.facts()}
        used_ids.update(row["episode_id"] for row in self.rules())
        all_sources = [source for source in self.sources() if source["id"] in used_ids]
        source_coverage_complete = len(all_sources) <= max_sources
        selected = all_sources[:max_sources]
        candidate_ids = [row["id"] for row in selected]
        candidates = [{"id": row["id"], "label": row["label"]} for row in selected]
        baseline_by_key = {_binding_key(row["bindings"]): row for row in baseline["answers"]}
        failures = {key: [] for key in baseline_by_key}
        single_failures = {key: set() for key in baseline_by_key}
        evaluations = []
        alternatives = []
        alternative_keys = set()
        alternatives_truncated = False
        actual_evaluations = 0
        pruned_pairs = 0
        budget_exhausted = False
        uncertain_evaluations = 0

        def evaluate(episode_combo):
            nonlocal actual_evaluations, alternatives_truncated, uncertain_evaluations
            result = self.ask(query_text, max_answers=20, withheld_episode_ids=episode_combo)
            actual_evaluations += 1
            result_by_key = {_binding_key(row["bindings"]): row for row in result["answers"]}
            states = {}
            truncated_proof_bindings = []
            for key in baseline_by_key:
                if key in result_by_key:
                    states[key] = "supported"
                    proof = result_by_key[key]["proof"]
                    if self._has_truncated_proof(proof):
                        truncated_proof_bindings.append(baseline_by_key[key]["bindings"])
                    original_proof = baseline_by_key[key]["proof"]
                    proof_key = json.dumps(proof, sort_keys=True, separators=(",", ":"))
                    original_key = json.dumps(original_proof, sort_keys=True, separators=(",", ":"))
                    if proof_key != original_key:
                        alt_key = (key, tuple(episode_combo), proof_key)
                        if alt_key not in alternative_keys:
                            alternative_keys.add(alt_key)
                            if len(alternatives) < MAX_ALTERNATIVE_PROOFS:
                                alternatives.append({"binding": baseline_by_key[key]["bindings"],
                                                    "withheld_source_episode_ids": list(episode_combo),
                                                    "proof": proof})
                            else:
                                alternatives_truncated = True
                elif result["search_complete"] and not result["answers_truncated"]:
                    states[key] = "unsupported"
                    failures[key].append(tuple(episode_combo))
                    if len(episode_combo) == 1:
                        single_failures[key].add(episode_combo[0])
                else:
                    states[key] = "incomplete"
            if "incomplete" in states.values() or truncated_proof_bindings:
                uncertain_evaluations += 1
            evaluations.append({"withheld_source_episode_ids": list(episode_combo),
                                "resulting_status": result["status"], "binding_status": states,
                                "truncated_proof_bindings": truncated_proof_bindings,
                                "search_complete": result["search_complete"],
                                "answers_truncated": result["answers_truncated"]})

        for source_id in candidate_ids:
            if actual_evaluations >= max_evaluations:
                budget_exhausted = True
                break
            evaluate((source_id,))
        if max_combination_size == 2 and not budget_exhausted:
            for pair in itertools.combinations(candidate_ids, 2):
                # A pair cannot be minimal for an answer already lost when
                # either member is removed alone. Skip only when this is true
                # for every baseline answer binding.
                if all(any(source_id in single_failures[key] for source_id in pair)
                       for key in baseline_by_key):
                    pruned_pairs += 1
                    continue
                if actual_evaluations >= max_evaluations:
                    budget_exhausted = True
                    break
                evaluate(pair)

        minimal = []
        for key, combos in failures.items():
            minimal_combos = []
            for combo in sorted(set(combos), key=lambda item: (len(item), item)):
                if any(set(prior).issubset(combo) for prior in minimal_combos):
                    continue
                minimal_combos.append(combo)
            for combo in minimal_combos:
                minimal.append({"binding": baseline_by_key[key]["bindings"],
                                "source_episode_ids": list(combo)})

        total_singles = len(candidate_ids)
        total_pairs = len(candidate_ids) * (len(candidate_ids) - 1) // 2 if max_combination_size == 2 else 0
        evaluated_single_ids = {tuple(row["withheld_source_episode_ids"]) for row in evaluations if len(row["withheld_source_episode_ids"]) == 1}
        singles_complete = len(evaluated_single_ids) == total_singles
        combinations_complete = singles_complete and (max_combination_size == 1 or
            actual_evaluations + pruned_pairs == total_singles + total_pairs)
        complete = (source_coverage_complete and combinations_complete and not budget_exhausted
                    and not baseline_incomplete and uncertain_evaluations == 0 and not alternatives_truncated)
        reasons = []
        if not source_coverage_complete:
            reasons.append("Source inventory exceeded max_sources; only earliest episodes were included.")
        if budget_exhausted or not combinations_complete:
            reasons.append("Evaluation budget ended before all candidate combinations were evaluated or safely pruned.")
        if baseline_incomplete:
            reasons.append("Baseline answer list or reasoning search was incomplete.")
        if uncertain_evaluations:
            reasons.append("Some omission evaluations could not determine whether a baseline answer remained supported.")
        if alternatives_truncated:
            reasons.append("Alternative proof output exceeded its display cap.")
        return {"query": query_text, "status": "complete" if complete else "incomplete",
                "baseline": baseline, "candidate_source_episode_count": len(all_sources),
                "candidate_source_episodes": candidates, "max_combination_size": max_combination_size,
                "evaluation_budget": max_evaluations, "evaluations_performed": actual_evaluations,
                "combinations_pruned_as_nonminimal": pruned_pairs,
                "evaluations": evaluations, "minimal_failure_sets": minimal,
                "alternative_surviving_proofs": alternatives,
                "alternative_proofs_truncated": alternatives_truncated,
                "coverage": {"complete": complete, "reasons": reasons,
                             "candidate_source_coverage_complete": source_coverage_complete,
                             "candidate_combinations_complete": combinations_complete,
                             "potential_single_and_pair_combinations": total_singles + total_pairs},
                "persistent_knowledge_changed": False}
