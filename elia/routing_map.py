"""Bounded verified routing map for ELIA experiments.

This module learns which already-available route is useful for a task class.
It does not change model weights, persist private data, or claim that a route
is correct without an explicit verified outcome.
"""
import math


class RoutingMapError(ValueError):
    """Invalid routing-map input."""


class VerifiedRoutingMap:
    """Small uncertainty-aware map over stable task and route identifiers."""

    schema = "RoutingMap.v1"

    def __init__(self, routes, exploration=0.35):
        if not isinstance(routes, (list, tuple)) or not routes:
            raise RoutingMapError("routes must be a non-empty list")
        if len(routes) > 64 or any(not isinstance(x, str) or not x or len(x) > 80 for x in routes):
            raise RoutingMapError("routes must contain at most 64 short non-empty strings")
        if len(set(routes)) != len(routes):
            raise RoutingMapError("routes must be unique")
        if not isinstance(exploration, (int, float)) or not 0 <= exploration <= 10:
            raise RoutingMapError("exploration must be between 0 and 10")
        self.routes = tuple(sorted(routes))
        self.exploration = float(exploration)
        self._stats = {}

    def _task_stats(self, task):
        if not isinstance(task, str) or not task or len(task) > 80:
            raise RoutingMapError("task must be a short non-empty string")
        return self._stats.setdefault(task, {})

    def _validate_candidates(self, candidates):
        if not isinstance(candidates, (list, tuple)) or not candidates:
            raise RoutingMapError("candidates must be non-empty")
        if len(candidates) > len(self.routes):
            raise RoutingMapError("candidate list exceeds configured routes")
        if any(route not in self.routes for route in candidates):
            raise RoutingMapError("candidate is not a configured route")
        if len(set(candidates)) != len(candidates):
            raise RoutingMapError("candidates must be unique")
        return tuple(sorted(candidates))

    def choose(self, task, candidates, fallback=None):
        """Choose one candidate using a deterministic UCB-style score.

        Unobserved candidates are explored first. Ties are resolved by stable
        route ID, so replay is deterministic.
        """
        if not isinstance(task, str) or not task or len(task) > 80: raise RoutingMapError("task must be a short non-empty string")
        stats = self._stats.get(task, {})
        candidates = self._validate_candidates(candidates)
        if fallback is not None and fallback not in candidates:
            raise RoutingMapError("fallback must be one of the candidates")
        scored = []
        for route in candidates:
            item = stats.get(route, {"successes": 0, "failures": 0, "cost": 0.0})
            trials = item["successes"] + item["failures"]
            if trials == 0:
                score = 2.0
            else:
                mean = (item["successes"] + 1.0) / (trials + 2.0)
                score = mean + self.exploration / math.sqrt(trials)
            scored.append((score, route))
        best_score = max(score for score, _ in scored)
        winners = [route for score, route in scored if abs(score - best_score) <= 1e-12]
        if fallback in winners:
            return fallback
        return min(winners)

    def observe(self, task, route, outcome, verified=False, cost=0.0):
        """Record one verified outcome; unverified feedback is ignored."""
        stats = self._task_stats(task)
        if route not in self.routes:
            raise RoutingMapError("route is not configured")
        if outcome not in ("success", "failure"):
            raise RoutingMapError("outcome must be success or failure")
        if not isinstance(verified, bool):
            raise RoutingMapError("verified must be boolean")
        if not isinstance(cost, (int, float)) or cost < 0 or cost > 1000000:
            raise RoutingMapError("cost must be a non-negative bounded number")
        if not verified:
            return {"updated": False, "reason": "unverified"}
        item = stats.setdefault(route, {"successes": 0, "failures": 0, "cost": 0.0})
        item["successes" if outcome == "success" else "failures"] += 1
        item["cost"] += float(cost)
        return {"updated": True, "route": route, "outcome": outcome}

    def snapshot(self):
        return {
            "schema": self.schema,
            "routes": list(self.routes),
            "exploration": self.exploration,
            "tasks": {
                task: {route: dict(values) for route, values in sorted(route_stats.items())}
                for task, route_stats in sorted(self._stats.items())
            },
        }

    def stats(self):
        trials = successes = 0
        for route_stats in self._stats.values():
            for item in route_stats.values():
                successes += item["successes"]
                trials += item["successes"] + item["failures"]
        return {
            "tasks": len(self._stats),
            "trials": trials,
            "successes": successes,
            "success_rate": successes / trials if trials else 0.0,
        }

