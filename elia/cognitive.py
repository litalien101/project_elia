"""CPU-only router combining exact math, symbolic proofs, and memory evidence."""
import re

from .math_tutor import MathTutorError, solve
from .reasoning import ReasoningError, ReasoningStore, parse_atom
from .store import MemoryStore, StoreError
from .inference_plan import InferencePlanner


ATOM_QUERY = re.compile(r"^[a-z][a-z0-9_]*\([^()]*\)$")
MATH_CUE = re.compile(r"(?:[+*/=%]|\bminus\b|\btimes\b|\bdivided by\b|\bpercent\b|\bratio\b|\bproportion\b|\bsolve\b|\bof\s+\d)", re.I)
STOP_WORDS = {"a", "about", "am", "an", "and", "are", "can", "did", "do", "does", "for", "from", "have", "help", "i", "in", "is", "it", "know", "me", "my", "of", "please", "remember", "tell", "that", "the", "this", "to", "was", "what", "when", "where", "which", "who", "why", "with", "you"}


class CognitiveEngine:
    """Routes a single question to a bounded, inspectable local method."""

    def __init__(self, home):
        self.home = home

    def investigate(self, query, max_gaps=8, candidates_per_gap=3):
        """Pair bounded symbolic gaps with local lexical evidence leads."""
        if not 1 <= max_gaps <= 8 or not 1 <= candidates_per_gap <= 3:
            raise ValueError("Investigation limits exceed the configured safety bounds.")

        reasoning = ReasoningStore(self.home)
        try:
            gaps = reasoning.explain_gaps(query)
        finally:
            reasoning.close()

        result = {
            "query": gaps["query"],
            "status": gaps["status"],
            "gap_analysis": gaps,
            "evidence_candidates": [],
            "candidate_search_truncated": False,
            "knowledge_records_changed": False,
            "interpretation": (
                "Lexical matches below are leads to inspect, not proof of a missing fact. "
                "Confirm a claim against its source before adding it to the reasoning store."
            ),
        }
        if gaps["status"] not in ("gap_found", "partial"):
            result["interpretation"] = gaps["interpretation"]
            return result

        missing = []
        seen = set()
        for plan in gaps["minimal_gap_plans"]:
            for fact in plan["missing_facts"]:
                if fact not in seen:
                    seen.add(fact)
                    missing.append(fact)
        if len(missing) > max_gaps:
            result["candidate_search_truncated"] = True
            missing = missing[:max_gaps]

        memory = MemoryStore(self.home)
        try:
            for fact in missing:
                atom = parse_atom(fact, allow_variables=False)
                terms = atom[1] or (atom[0],)
                tokens = []
                for term in terms:
                    tokens.extend(re.findall(r"[^\W_]+", term, flags=re.UNICODE))
                search_query = " ".join(tokens[:20])
                candidates = memory.search(search_query, limit=candidates_per_gap) if search_query else []
                result["evidence_candidates"].append({
                    "candidate_fact": fact,
                    "search_query": search_query,
                    "matches": [
                        {
                            "memory_id": row["id"],
                            "source_event_id": row["source_event_id"],
                            "scope": row["scope"],
                            "created_at": row["created_at"],
                            "updated_at": row["updated_at"],
                            "text": row["body"][:1200],
                            "text_truncated": len(row["body"]) > 1200,
                            "match_kind": "lexical lead; not verified support",
                        }
                        for row in candidates
                    ],
                })
        finally:
            memory.close()
        return result

    def plan(self, question, repo_root=None):
        """Build an inspectable route before optional model inference."""
        return InferencePlanner(self.home).build(question, repo_root=repo_root)

    def think(self, question):
        if not isinstance(question, str) or not question.strip() or len(question) > 4000:
            raise ValueError("Question must contain 1 to 4,000 characters.")
        question = question.strip()
        if ATOM_QUERY.fullmatch(question):
            store = ReasoningStore(self.home)
            try:
                proof = store.ask(question)
            finally:
                store.close()
            return {"route": "local_rule_inference", "status": proof["status"],
                    "answer": proof["interpretation"], "evidence": proof["answers"],
                    "limits": "Only explicit facts and stored Horn rules were used; no proof is not proof of falsehood."}
        if MATH_CUE.search(question):
            try:
                result = solve(question)
                return {"route": "deterministic_math", "status": "solved", "answer": result,
                        "evidence": [], "limits": "Only ELIA's documented math grammar is supported."}
            except MathTutorError:
                pass
        tokens = [token.lower() for token in re.findall(r"[^\W_]+", question, flags=re.UNICODE)
                  if token.lower() not in STOP_WORDS and len(token) > 1]
        query = " ".join(tokens[:20])
        if query:
            store = MemoryStore(self.home)
            try:
                rows = store.search(query, limit=5)
            except StoreError:
                rows = []
            finally:
                store.close()
            if rows:
                evidence = [{"memory_id": row["id"], "source_event_id": row["source_event_id"],
                             "scope": row["scope"], "text": row["body"]} for row in rows]
                return {"route": "local_memory_retrieval", "status": "evidence_found",
                        "answer": "These saved notes may help answer your question. I am showing the source text without adding an unsupported conclusion.",
                        "evidence": evidence, "limits": "Lexical search can miss paraphrases; review each note and its source."}
        return {"route": "no_local_match", "status": "unknown",
                "answer": "I cannot establish an answer from my local reasoning tools and saved evidence yet.",
                "evidence": [], "limits": "No general language model is used. Add explicit facts/rules or save relevant sourced notes; unknown does not mean false."}
