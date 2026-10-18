"""Deterministic bounded dependency lattice for composite cognitive cycles."""
import copy
import json
from collections import defaultdict, deque

MAX_NODES = 128
MAX_DEPTH = 64


class LatticeError(ValueError):
    pass


class DependencyLattice:
    def __init__(self, nodes):
        if not isinstance(nodes, (list, tuple)) or not nodes or len(nodes) > MAX_NODES:
            raise LatticeError("nodes must contain 1..{} items".format(MAX_NODES))
        self._nodes = {}
        self._edges = defaultdict(set)
        self._reverse = defaultdict(set)
        for ordinal, node in enumerate(nodes):
            if not isinstance(node, dict):
                raise LatticeError("each node must be an object")
            node_id = node.get("id")
            if not isinstance(node_id, str) or not node_id or len(node_id) > 120 or node_id in self._nodes:
                raise LatticeError("node ids must be unique short strings")
            deps = node.get("depends_on", [])
            if not isinstance(deps, (list, tuple, set)) or any(not isinstance(dep, str) for dep in deps):
                raise LatticeError("depends_on must be string ids")
            requires_success = node.get("requires_success", False)
            if not isinstance(requires_success, bool):
                raise LatticeError("requires_success must be boolean")
            self._nodes[node_id] = {"id": node_id, "ordinal": ordinal, "payload": node.get("payload"),
                                    "requires_success": requires_success}
            for dep in deps:
                self._edges[node_id].add(dep)
                self._reverse[dep].add(node_id)
        unknown = sorted(dep for deps in self._edges.values() for dep in deps if dep not in self._nodes)
        if unknown:
            raise LatticeError("unknown dependency: {}".format(unknown[0]))
        self._order = self._topological_order()
        self._shared_hits = 0
        self._unique_resolutions = 0
        self._anti_certificates = 0

    def _topological_order(self):
        indegree = {node_id: len(self._edges[node_id]) for node_id in self._nodes}
        ready = [node_id for node_id, degree in indegree.items() if degree == 0]
        order = []
        depth = {node_id: 1 for node_id in ready}
        while ready:
            ready.sort(key=lambda node_id: (depth[node_id], self._nodes[node_id]["ordinal"], node_id))
            current = ready.pop(0)
            order.append(current)
            if depth[current] > MAX_DEPTH:
                raise LatticeError("lattice depth exceeds {}".format(MAX_DEPTH))
            for child in sorted(self._reverse[current]):
                indegree[child] -= 1
                depth[child] = max(depth.get(child, 1), depth[current] + 1)
                if indegree[child] == 0:
                    ready.append(child)
        if len(order) != len(self._nodes):
            raise LatticeError("dependency cycle")
        return tuple(order)

    def topology(self):
        """Return bounded topology diagnostics without changing execution."""
        node_ids = sorted(self._nodes)
        undirected = {node_id: set() for node_id in node_ids}
        for child, parents in self._edges.items():
            for parent in parents:
                undirected[child].add(parent)
                undirected[parent].add(child)
        components = 0
        seen = set()
        for node_id in node_ids:
            if node_id in seen:
                continue
            components += 1
            stack = [node_id]
            while stack:
                current = stack.pop()
                if current in seen:
                    continue
                seen.add(current)
                stack.extend(sorted(undirected[current] - seen))
        edge_count = sum(len(parents) for parents in self._edges.values())
        node_count = len(node_ids)
        cycle_excess = max(0, edge_count - node_count + components)
        density = 0.0 if node_count < 2 else edge_count / float(node_count * (node_count - 1))
        risk = node_count >= 8 and cycle_excess >= 2 and density >= 0.2
        return {"nodes": node_count, "edges": edge_count, "components": components,
                "cycle_excess": cycle_excess, "density": round(density, 6),
                "explosion_risk": risk}

    def order(self):
        return list(self._order)

    def execute(self, resolver):
        results = {}
        shared = {}
        for node_id in self._order:
            payload = self._nodes[node_id]["payload"]
            if self._nodes[node_id]["requires_success"]:
                failed = []
                for dependency in sorted(self._edges[node_id]):
                    dep_result = results[dependency]
                    status = dep_result.get("status") if isinstance(dep_result, dict) else None
                    if status is None and isinstance(dep_result, dict):
                        nested = dep_result.get("result")
                        status = nested.get("status") if isinstance(nested, dict) else None
                    if status not in ("proved", "found", "complete", "conditional_proof_found", "success"):
                        failed.append(dependency)
                if failed:
                    results[node_id] = {"status": "blocked", "reason": "dependency_failed",
                                        "dependencies": failed,
                                        "anti_certificate": {"kind": "dependency_failure",
                                                              "node": node_id,
                                                              "blocked_by": failed}}
                    self._anti_certificates += 1
                    continue
            key = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=list)
            if key in shared:
                results[node_id] = copy.deepcopy(shared[key])
                if isinstance(results[node_id], dict):
                    results[node_id]["lattice_route"] = "shared_certificate"
                self._shared_hits += 1
                continue
            result = resolver(payload, dict(results))
            shared[key] = copy.deepcopy(result)
            results[node_id] = result
            self._unique_resolutions += 1
        return results

    def stats(self):
        return {"nodes": len(self._nodes), "unique_resolutions": self._unique_resolutions,
                "shared_hits": self._shared_hits, "anti_certificates": self._anti_certificates,
                "order": self.order()}
