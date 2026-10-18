"""Bounded integration loop for ELIA's functional cognitive modules."""
from elia.abduction import diagnose
from elia.adaptive import VerifiedProofCache
from elia.planning import plan
from elia.workspace import WorkspaceCoordinator, WorkspaceError
from elia.nogood import NogoodTable
from elia.subgoals import SubgoalGraph
from elia.support_sensitivity import analyze as analyze_support
from elia.intervention import optimize as optimize_intervention
from elia.policy import synthesize as synthesize_policy
from elia.validity_envelope import compute as compute_envelope
from elia.policy_composition import compose as compose_policies
from elia.policy_handoff import verify as verify_handoff
from elia.observation_reconcile import reconcile as reconcile_observations
from elia.observation_analysis import analyze as analyze_observations
from elia.observation_strategy import plan as plan_observations
from elia.avatar_intent import compile_intent
from elia.lattice import DependencyLattice, LatticeError
from elia.locality_scheduler import LocalityScheduler

MAX_PAYLOAD_KEYS = 32


class CognitiveLoopError(ValueError):
    """Invalid cognitive-cycle request."""


class CognitiveLoop:
    """Route one typed request through workspace arbitration and a specialist."""
    def __init__(self, store=None, workspace=None, cache=None, nogoods=None, subgoals=None, routing_map=None, task_router=None, locality_scheduler=None):
        self.store = store
        self.workspace = workspace or WorkspaceCoordinator()
        self.cache = cache or (VerifiedProofCache(store) if store is not None else None)
        self.nogoods = nogoods or NogoodTable()
        self.subgoals = subgoals or SubgoalGraph()
        self.routing_map = routing_map
        self.task_router = task_router
        if locality_scheduler is not None and not isinstance(locality_scheduler, LocalityScheduler):
            raise CognitiveLoopError("locality_scheduler must be a LocalityScheduler")
        self.locality_scheduler = locality_scheduler
        if self.cache is not None and self.store is None:
            self.store = self.cache.store
        self._sequence = 0

    def _request_id(self, request):
        supplied = request.get("id")
        if supplied is not None:
            if not isinstance(supplied, str) or not supplied or len(supplied) > 120:
                raise CognitiveLoopError("request id must be a non-empty short string")
            return supplied
        self._sequence += 1
        return "cycle-{}".format(self._sequence)

    @staticmethod
    def _status_outcome(status):
        if status in ("proved", "found", "complete", "conditional_proof_found"):
            return "success"
        if status in ("unknown", "no_plan", "no_explanation", "no_new_proof"):
            return "failure"
        return "partial"

    def process(self, request):
        if not isinstance(request, dict):
            raise CognitiveLoopError("request must be an object")
        if len(request) > MAX_PAYLOAD_KEYS:
            raise CognitiveLoopError("request has too many fields")
        kind = request.get("kind")
        if kind not in ("query", "diagnose", "plan", "what_if", "support", "intervene", "policy", "envelope", "compose", "handoff", "reconcile", "observe", "probe", "avatar"):
            raise CognitiveLoopError("kind must be query, diagnose, plan, what_if, support, intervene, policy, envelope, compose, handoff, reconcile, observe, probe, or avatar")
        request_id = self._request_id(request)
        payload = {key: value for key, value in request.items() if key not in ("id", "salience", "urgency")}
        self.workspace.submit_experience({"id": request_id, "kind": "goal" if kind == "plan" else "observation",
                                          "payload": payload, "salience": request.get("salience", 0),
                                          "urgency": request.get("urgency", 0)})
        broadcast = self.workspace.tick()
        if kind in ("query", "diagnose", "what_if", "support", "intervene") and self.store is None:
            raise CognitiveLoopError("this request kind requires a reasoning store")
        payload = {key: value for key, value in request.items() if key not in ("id", "salience", "urgency")}
        context = self._store_context() if self.store is not None else {"store": "none"}
        selected_route = kind
        route_candidates = [kind]
        routing_task = "query"
        if self.task_router is not None and kind == "query":
            route_text = request.get("text") or request.get("query") or ""
            routing_task = self.task_router.classify(route_text)
        if self.routing_map is not None and kind == "query":
            route_candidates = ["adaptive_query", "direct_query"]
            selected_route = self.routing_map.choose(
                routing_task, route_candidates, fallback="adaptive_query")
        subgoal_key = kind if selected_route == kind else kind + ":" + selected_route
        def resolve():
            if kind == "policy":
                return synthesize_policy(request.get("initial_facts", []), request.get("goal_facts", []),
                                         request.get("actions", []), request.get("invariants", []),
                                         max_depth=request.get("max_depth", 8),
                                         max_nodes=request.get("max_nodes", 2000))
            if kind == "envelope":
                return compute_envelope(request.get("initial_facts", []), request.get("goal_facts", []),
                                        request.get("actions", []), request.get("assumptions", []),
                                        request.get("invariants", []),
                                        max_depth=request.get("max_depth", 8),
                                        max_nodes=request.get("max_nodes", 2000),
                                        max_worlds=request.get("max_worlds", 4096),
                                        max_supports=request.get("max_supports", 256))
            if kind == "compose":
                return compose_policies(request.get("policies", []),
                                        max_conflicts=request.get("max_conflicts", 128))
            if kind == "handoff":
                return verify_handoff(request.get("upstream_guarantees", []),
                                      request.get("downstream_requirements", []),
                                      request.get("forbidden_facts", []),
                                      request.get("background_facts", []),
                                      request.get("complete", True))
            if kind == "reconcile":
                return reconcile_observations(request.get("candidate_states", []),
                                              request.get("observations", {}),
                                              request.get("policies", []),
                                              max_states=request.get("max_states", 512))
            if kind == "observe":
                return analyze_observations(request.get("supports", []),
                                            request.get("observations", {}),
                                            request.get("complete", False),
                                            max_probes=request.get("max_probes", 128))
            if kind == "probe":
                return plan_observations(request.get("supports", []), request.get("observations", {}),
                                         request.get("costs", {}), request.get("max_depth", 3),
                                         request.get("max_nodes", 512))
            if kind == "avatar":
                return compile_intent(request.get("intent", ""), request.get("animation", ""),
                                      request.get("reasoning_status", "unknown"),
                                      request.get("preconditions", []), request.get("known_facts", []),
                                      request.get("allowed_transitions", []), request.get("current_state", "idle"),
                                      request.get("safe_state", "idle"))
            if kind == "query":
                query = request.get("query")
                if selected_route == "direct_query" or self.cache is None:
                    return self.store.ask(query)
                return self.cache.ask(query)
            if kind == "what_if":
                return self.store.what_if(request.get("query"), request.get("assumptions", []))
            if kind == "support":
                return analyze_support(self.store, request.get("query"),
                                       max_answers=request.get("max_answers", 20),
                                       max_candidates=request.get("max_candidates", 16))
            if kind == "intervene":
                return optimize_intervention(self.store, request.get("query"),
                                             request.get("interventions", []),
                                             max_changes=request.get("max_changes", 2),
                                             top_k=request.get("top_k", 5))
            if kind == "diagnose":
                return diagnose(self.store, request.get("query"), request.get("assumables", []),
                                constraints=request.get("constraints", []),
                                max_hypotheses=request.get("max_hypotheses", 4),
                                max_cost=request.get("max_cost", 100),
                                max_candidates=request.get("max_candidates", 1000),
                                max_results=request.get("max_results", 20))
            return plan(request.get("initial_facts", []), request.get("goal_facts", []),
                        request.get("actions", []), request.get("rules", []),
                        max_depth=request.get("max_depth", 8),
                        max_expansions=request.get("max_expansions", 5000),
                        nogoods=self.nogoods)
        result = self.subgoals.resolve(subgoal_key, payload, context, resolve)
        feedback = request.get("route_feedback")
        if self.routing_map is not None and isinstance(feedback, dict):
            self.routing_map.observe(
                routing_task, selected_route, feedback.get("outcome"),
                verified=feedback.get("verified", False),
                cost=feedback.get("cost", 0.0))
        status = result.get("status", "partial")
        episode = self.workspace.record_episode({
            "id": request_id + ":episode", "tick": broadcast["tick"],
            "goal": request.get("query", ",".join(request.get("goal_facts", [])) or kind),
            "outcome": self._status_outcome(status), "utility": int(request.get("urgency", 0)),
            "payload": {"kind": kind, "status": status},
        })
        routing = {"selected": selected_route, "candidates": route_candidates,
                   "map_used": self.routing_map is not None}
        if self.task_router is not None and kind == "query":
            routing.update({"task_family": routing_task, "classifier_used": True})
        return {"schema": "CognitiveCycle.v1", "request_id": request_id,
                "route": kind, "broadcast": broadcast, "result": result,
                "episode": episode, "persistent_reasoning_mutated": False,
                "routing": routing}

    def process_batch(self, requests):
        """Run a bounded deterministic dependency batch through existing routes."""
        if not isinstance(requests, (list, tuple)) or not requests:
            raise CognitiveLoopError("batch must contain requests")
        scheduled_requests = requests
        if self.locality_scheduler is not None:
            scheduled_requests = self.locality_scheduler.schedule(requests)
        nodes = []
        for request in scheduled_requests:
            if not isinstance(request, dict):
                raise CognitiveLoopError("batch requests must be objects")
            payload = dict(request)
            node_id = payload.pop("id", None)
            dependencies = payload.pop("depends_on", [])
            requires_success = payload.pop("requires_success", False)
            if not isinstance(node_id, str) or not node_id:
                raise CognitiveLoopError("batch request ids are required")
            nodes.append({"id": node_id, "depends_on": dependencies, "requires_success": requires_success, "payload": payload})
        try:
            lattice = DependencyLattice(nodes)
        except LatticeError as exc:
            raise CognitiveLoopError(str(exc)) from exc
        def resolve(payload, completed):
            return self.process(payload)
        results = lattice.execute(resolve)
        dependency_map = {node["id"]: sorted(node.get("depends_on", [])) for node in nodes}
        for node_id, result in results.items():
            result["dependency_ids"] = dependency_map[node_id]
        batch = {"schema": "CognitiveBatch.v1", "order": lattice.order(),
                 "topology": lattice.topology(),
                 "shared_subgoals": lattice.stats()["shared_hits"], "results": results}
        if self.locality_scheduler is not None:
            batch["locality"] = {"scheduler_used": True,
                                  "scheduled_order": [node["id"] for node in nodes]}
        return batch

    def _store_context(self):
        facts = [dict(row) for row in self.store.facts()]
        rules = [dict(row) for row in self.store.rules()]
        sources = [dict(row) for row in self.store.sources()]
        return {"facts": sorted((row.get("id"), row.get("atom"), row.get("source"), row.get("episode_id")) for row in facts),
                "rules": sorted((row.get("id"), row.get("rule_text"), row.get("source"), row.get("episode_id")) for row in rules),
                "sources": sorted((row.get("id"), row.get("label")) for row in sources)}

    def replay(self, limit=20):
        return self.workspace.replay(limit)
