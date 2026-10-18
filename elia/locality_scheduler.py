"""Bounded stable task-family locality scheduler.

This orders independent work for cache locality; it does not execute requests
or claim that requests are safe to reorder when dependencies exist.
"""


class LocalitySchedulerError(ValueError):
    """Invalid locality-scheduler input."""


class LocalityScheduler:
    """Group independent request records by stable task-family key."""

    schema = "LocalityScheduler.v1"

    def __init__(self, family_key="task_family", max_requests=256):
        if not isinstance(family_key, str) or not family_key or len(family_key) > 80:
            raise LocalitySchedulerError("family_key must be a short non-empty string")
        if not isinstance(max_requests, int) or max_requests < 1 or max_requests > 4096:
            raise LocalitySchedulerError("max_requests must be bounded")
        self.family_key = family_key
        self.max_requests = max_requests

    def schedule(self, requests):
        if not isinstance(requests, (list, tuple)) or not requests:
            raise LocalitySchedulerError("requests must be a non-empty list")
        if len(requests) > self.max_requests:
            raise LocalitySchedulerError("request batch exceeds configured bound")
        groups = {}
        order = []
        for request in requests:
            if not isinstance(request, dict):
                raise LocalitySchedulerError("each request must be an object")
            if "depends_on" in request:
                raise LocalitySchedulerError("dependency-bearing requests cannot be locality-scheduled")
            family = request.get(self.family_key)
            if not isinstance(family, str) or not family or len(family) > 120:
                raise LocalitySchedulerError("each request needs a bounded task family")
            if family not in groups:
                groups[family] = []
                order.append(family)
            groups[family].append(request)
        return [request for family in order for request in groups[family]]
