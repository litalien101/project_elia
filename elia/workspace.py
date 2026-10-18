"""Bounded global-workspace coordination for ELIA's functional cognitive layers."""
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Tuple

MAX_PENDING = 64
MAX_WORKSPACE = 5
MAX_MOTIVATIONS = 32
MAX_EPISODES = 10000
MAX_REPLAY_BATCH = 20
VALID_OUTCOMES = frozenset(("success", "failure", "partial"))


class WorkspaceError(ValueError):
    """Invalid or over-budget workspace input."""


@dataclass(frozen=True)
class Experience:
    id: str
    kind: str
    payload: Dict[str, Any]
    salience: int = 0
    urgency: int = 0
    surprise: int = 0
    goal_relevance: int = 0
    confidence: int = 100
    expires_at: Optional[int] = None

    def score(self) -> int:
        return (self.salience + self.urgency + self.surprise +
                self.goal_relevance + self.confidence)

    def task(self) -> str:
        return {"goal": "plan", "observation": "diagnose", "alert": "diagnose",
                "reflection": "reflect", "fact": "infer"}.get(self.kind, "infer")

    def as_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "kind": self.kind, "payload": dict(self.payload),
                "salience": self.salience, "urgency": self.urgency,
                "surprise": self.surprise, "goal_relevance": self.goal_relevance,
                "confidence": self.confidence, "expires_at": self.expires_at,
                "score": self.score(), "task": self.task()}


@dataclass(frozen=True)
class Motivation:
    id: str
    drive: str
    urgency: int = 0
    penalty: int = 0
    goal_relevance: int = 0

    def score(self) -> int:
        return self.urgency + self.goal_relevance - self.penalty

    def as_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "drive": self.drive, "urgency": self.urgency,
                "penalty": self.penalty, "goal_relevance": self.goal_relevance,
                "score": self.score()}


@dataclass(frozen=True)
class Episode:
    id: str
    tick: int
    goal: str
    outcome: str
    utility: int
    payload: Dict[str, Any]

    def as_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "tick": self.tick, "goal": self.goal,
                "outcome": self.outcome, "utility": self.utility,
                "payload": dict(self.payload)}


class WorkspaceCoordinator:
    """Single-threaded deterministic selection, broadcast, and replay loop."""
    def __init__(self, capacity=MAX_WORKSPACE, max_pending=MAX_PENDING,
                 max_episodes=MAX_EPISODES):
        if not isinstance(capacity, int) or not 1 <= capacity <= MAX_WORKSPACE:
            raise WorkspaceError("capacity must be between 1 and {}".format(MAX_WORKSPACE))
        if not isinstance(max_pending, int) or not 1 <= max_pending <= MAX_PENDING:
            raise WorkspaceError("max_pending must be between 1 and {}".format(MAX_PENDING))
        if not isinstance(max_episodes, int) or not 1 <= max_episodes <= MAX_EPISODES:
            raise WorkspaceError("max_episodes must be between 1 and {}".format(MAX_EPISODES))
        self.capacity = capacity
        self.max_pending = max_pending
        self.max_episodes = max_episodes
        self.tick_index = 0
        self._pending: Dict[str, Experience] = {}
        self._motivations: Dict[str, Motivation] = {}
        self._episodes: List[Episode] = []
        self._replayed = set()

    @staticmethod
    def _bounded_int(value, name, low=-1000, high=1000):
        if not isinstance(value, int) or isinstance(value, bool) or not low <= value <= high:
            raise WorkspaceError("{} must be an integer between {} and {}".format(name, low, high))
        return value

    def submit_experience(self, experience):
        if isinstance(experience, Experience):
            item = experience
        elif isinstance(experience, dict):
            item = Experience(
                id=experience.get("id", ""), kind=experience.get("kind", ""),
                payload=experience.get("payload", {}),
                salience=experience.get("salience", 0), urgency=experience.get("urgency", 0),
                surprise=experience.get("surprise", 0), goal_relevance=experience.get("goal_relevance", 0),
                confidence=experience.get("confidence", 100), expires_at=experience.get("expires_at"))
        else:
            raise WorkspaceError("experience must be an object")
        if not isinstance(item.id, str) or not item.id or len(item.id) > 120:
            raise WorkspaceError("experience id is required")
        if not isinstance(item.kind, str) or not item.kind or len(item.kind) > 40:
            raise WorkspaceError("experience kind is required")
        if not isinstance(item.payload, dict):
            raise WorkspaceError("experience payload must be an object")
        for name in ("salience", "urgency", "surprise", "goal_relevance", "confidence"):
            self._bounded_int(getattr(item, name), name, 0, 100)
        if item.expires_at is not None and (not isinstance(item.expires_at, int) or item.expires_at < self.tick_index):
            raise WorkspaceError("expires_at must be a future tick")
        if item.id not in self._pending and len(self._pending) >= self.max_pending:
            raise WorkspaceError("workspace pending queue is full")
        self._pending[item.id] = item
        return item.as_dict()

    def submit_motivation(self, motivation):
        if isinstance(motivation, Motivation):
            item = motivation
        elif isinstance(motivation, dict):
            item = Motivation(id=motivation.get("id", ""), drive=motivation.get("drive", ""),
                              urgency=motivation.get("urgency", 0), penalty=motivation.get("penalty", 0),
                              goal_relevance=motivation.get("goal_relevance", 0))
        else:
            raise WorkspaceError("motivation must be an object")
        if not isinstance(item.id, str) or not item.id or not isinstance(item.drive, str) or not item.drive:
            raise WorkspaceError("motivation id and drive are required")
        for name in ("urgency", "penalty", "goal_relevance"):
            self._bounded_int(getattr(item, name), name, 0, 100)
        if item.id not in self._motivations and len(self._motivations) >= MAX_MOTIVATIONS:
            raise WorkspaceError("motivation queue is full")
        self._motivations[item.id] = item
        return item.as_dict()

    def record_episode(self, episode):
        if isinstance(episode, Episode):
            item = episode
        elif isinstance(episode, dict):
            item = Episode(id=episode.get("id", ""), tick=episode.get("tick", self.tick_index),
                           goal=episode.get("goal", ""), outcome=episode.get("outcome", ""),
                           utility=episode.get("utility", 0), payload=episode.get("payload", {}))
        else:
            raise WorkspaceError("episode must be an object")
        if not isinstance(item.id, str) or not item.id or not isinstance(item.goal, str) or not item.goal:
            raise WorkspaceError("episode id and goal are required")
        if item.outcome not in VALID_OUTCOMES:
            raise WorkspaceError("episode outcome must be success, failure, or partial")
        self._bounded_int(item.utility, "utility", -100, 100)
        if not isinstance(item.payload, dict):
            raise WorkspaceError("episode payload must be an object")
        if any(existing.id == item.id for existing in self._episodes):
            raise WorkspaceError("episode id already exists")
        self._episodes.append(item)
        if len(self._episodes) > self.max_episodes:
            self._episodes.pop(0)
        return item.as_dict()

    def tick(self):
        self.tick_index += 1
        self._pending = {key: item for key, item in self._pending.items()
                         if item.expires_at is None or item.expires_at >= self.tick_index}
        selected = sorted(self._pending.values(), key=lambda item: (-item.score(), item.id))[:self.capacity]
        for item in selected:
            self._pending.pop(item.id, None)
        motivation = sorted(self._motivations.values(), key=lambda item: (-item.score(), item.id))[:1]
        return {"schema": "WorkspaceBroadcast.v1", "tick": self.tick_index,
                "selected": [item.as_dict() for item in selected],
                "motivation": motivation[0].as_dict() if motivation else None,
                "channels": ["inference", "planning", "abduction", "reflection"],
                "pending_count": len(self._pending), "episode_count": len(self._episodes)}

    def replay(self, limit=MAX_REPLAY_BATCH):
        if not isinstance(limit, int) or not 1 <= limit <= MAX_REPLAY_BATCH:
            raise WorkspaceError("replay limit must be between 1 and {}".format(MAX_REPLAY_BATCH))
        candidates = [item for item in self._episodes if item.id not in self._replayed]
        candidates.sort(key=lambda item: ({"failure": 0, "partial": 1, "success": 2}[item.outcome], -item.utility, item.tick, item.id))
        chosen = candidates[:limit]
        self._replayed.update(item.id for item in chosen)
        return {"schema": "ReplayBatch.v1", "tick": self.tick_index,
                "episodes": [item.as_dict() for item in chosen],
                "rules_mutated": False, "persistent_reasoning_mutated": False,
                "remaining": len(candidates) - len(chosen)}

    def snapshot(self):
        return {"tick": self.tick_index, "pending": [item.as_dict() for item in sorted(self._pending.values(), key=lambda item: item.id)],
                "motivations": [item.as_dict() for item in sorted(self._motivations.values(), key=lambda item: item.id)],
                "episodes": [item.as_dict() for item in self._episodes], "replayed": sorted(self._replayed)}
