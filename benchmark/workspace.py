"""Synthetic checks for synchronized workspace and replay coordination."""
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from elia.workspace import WorkspaceCoordinator, WorkspaceError


def main():
    checks = []
    ws = WorkspaceCoordinator(capacity=2, max_pending=4, max_episodes=3)
    ws.submit_experience({"id":"low","kind":"fact","payload":{"x":1},"salience":1})
    ws.submit_experience({"id":"urgent","kind":"alert","payload":{"x":2},"urgency":90})
    ws.submit_experience({"id":"goal","kind":"goal","payload":{"x":3},"goal_relevance":80})
    ws.submit_motivation({"id":"drive","drive":"repair","urgency":70,"goal_relevance":20})
    first = ws.tick()
    assert [item["id"] for item in first["selected"]] == ["urgent", "goal"]
    assert first["selected"][0]["task"] == "diagnose"
    assert first["selected"][1]["task"] == "plan"
    assert first["motivation"]["drive"] == "repair"
    checks.append("capacity and salience arbitration")

    tie = WorkspaceCoordinator(capacity=1)
    tie.submit_experience({"id":"b","kind":"fact","payload":{},"salience":10})
    tie.submit_experience({"id":"a","kind":"fact","payload":{},"salience":10})
    assert tie.tick()["selected"][0]["id"] == "a"
    checks.append("deterministic tie break")

    expiry = WorkspaceCoordinator(capacity=1)
    expiry.submit_experience({"id":"expired","kind":"fact","payload":{},"expires_at":1})
    expiry.tick()
    assert expiry.tick()["selected"] == []
    checks.append("expiry removes stale input")

    replay = WorkspaceCoordinator(max_episodes=3)
    replay.record_episode({"id":"ok","tick":1,"goal":"g","outcome":"success","utility":10,"payload":{}})
    replay.record_episode({"id":"bad","tick":2,"goal":"g","outcome":"failure","utility":1,"payload":{}})
    replay.record_episode({"id":"partial","tick":3,"goal":"g","outcome":"partial","utility":5,"payload":{}})
    batch = replay.replay()
    assert [item["id"] for item in batch["episodes"]] == ["bad","partial","ok"]
    assert batch["rules_mutated"] is False and replay.replay()["episodes"] == []
    checks.append("failure-first append-only replay")

    deterministic = WorkspaceCoordinator(capacity=2)
    deterministic.submit_experience({"id":"x","kind":"observation","payload":{},"surprise":20})
    deterministic.submit_experience({"id":"y","kind":"reflection","payload":{},"confidence":80})
    snapshot_a = deterministic.tick()
    deterministic2 = WorkspaceCoordinator(capacity=2)
    deterministic2.submit_experience({"id":"y","kind":"reflection","payload":{},"confidence":80})
    deterministic2.submit_experience({"id":"x","kind":"observation","payload":{},"surprise":20})
    assert snapshot_a == deterministic2.tick()
    checks.append("input-order determinism")

    try:
        ws.submit_experience({"id":"bad","kind":"fact","payload":{},"confidence":101})
    except WorkspaceError:
        checks.append("invalid input rejected")
    else:
        raise AssertionError("invalid input accepted")

    print(json.dumps({"suite":"workspace","checks":len(checks),"passed":len(checks),"results":checks}, indent=2))

if __name__ == "__main__":
    main()
