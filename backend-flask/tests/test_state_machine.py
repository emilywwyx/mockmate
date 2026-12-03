import json

import pytest

import app as app_module
from state_machine import STAGE_MACHINE, StageConfigError, load_stage_machine

EXPECTED_STAGES = [
    "problem_introduction",
    "clarifying_questions",
    "approach_discussion",
    "coding_discussion",
    "complexity_analysis",
    "final_feedback",
]

CODE = "def two_sum(nums, target):\n    seen = {}\n    for i, n in enumerate(nums):\n        if target - n in seen:\n            return [seen[target - n], i]\n        seen[n] = i\n    return []\n"

# One candidate turn per stage change, in interview order.
TURNS = [
    ({"content": "Let me read the problem first."}, "clarifying_questions"),
    ({"content": "Can the input be empty, and are there duplicates?"}, "approach_discussion"),
    ({"content": "I would use a hash map from value to index.", "code": CODE}, "coding_discussion"),
    ({"content": "The time complexity is O(n).", "code": CODE}, "complexity_analysis"),
    ({"content": "Time is O(n) and space is O(n).", "code": CODE}, "final_feedback"),
]


def test_config_defines_six_stages_in_order():
    assert list(STAGE_MACHINE.stages) == EXPECTED_STAGES
    assert STAGE_MACHINE.initial == "problem_introduction"
    assert STAGE_MACHINE.terminal == "final_feedback"
    for current, following in zip(EXPECTED_STAGES, EXPECTED_STAGES[1:]):
        assert STAGE_MACHINE.next_stage[current] == following
    assert STAGE_MACHINE.next_stage["final_feedback"] == "final_feedback"


def test_app_and_llm_share_the_same_stage_definition():
    import llm

    assert app_module.STAGES == llm.STAGES == EXPECTED_STAGES


def test_resolve_follows_allowed_transitions():
    sm = STAGE_MACHINE
    assert sm.resolve("clarifying_questions", "approach_discussion") == "approach_discussion"
    # Skipping straight to the end is not allowed: the interview stays put.
    assert sm.resolve("problem_introduction", "final_feedback") == "problem_introduction"
    # Going back is not allowed either.
    assert sm.resolve("coding_discussion", "clarifying_questions") == "coding_discussion"
    # A made-up stage name is ignored.
    assert sm.resolve("approach_discussion", "lunch_break") == "approach_discussion"
    # No proposal means the default next stage; an unknown current stage starts over.
    assert sm.resolve("approach_discussion", None) == "coding_discussion"
    assert sm.resolve("intro", "clarifying_questions") == "clarifying_questions"


def _write(tmp_path, data):
    path = tmp_path / "stages.json"
    path.write_text(json.dumps(data))
    return path


def test_invalid_config_is_rejected(tmp_path):
    with pytest.raises(StageConfigError):
        load_stage_machine(_write(tmp_path, {"stages": []}))
    with pytest.raises(StageConfigError, match="unknown next"):
        load_stage_machine(_write(tmp_path, {"stages": [{"id": "a", "next": "zzz"}]}))
    with pytest.raises(StageConfigError, match="must match the stage order"):
        load_stage_machine(_write(tmp_path, {"stages": [
            {"id": "a", "next": "c"}, {"id": "b", "next": "c"}, {"id": "c", "next": "c"},
        ]}))


def test_stage_endpoint_serves_the_json_config(client):
    data = client.get("/api/stages").get_json()
    assert [s["id"] for s in data["stages"]] == EXPECTED_STAGES


def test_interview_walks_all_six_stages_in_order(client, node_calls):
    started = client.post("/api/interviews", json={"topic": "Arrays", "difficulty": "Easy"})
    assert started.status_code == 200
    session_id = started.get_json()["sessionId"]

    session = client.get(f"/api/interviews/{session_id}").get_json()
    visited = [session["stage"]]
    assert session["stageIndex"] == 0

    for body, expected in TURNS:
        res = client.post(f"/api/interviews/{session_id}/messages", json={"language": "Python", **body})
        assert res.status_code == 200, res.get_data(as_text=True)
        data = res.get_json()
        assert data["stage"] == expected
        assert data["stageIndex"] == EXPECTED_STAGES.index(expected)
        visited.append(data["stage"])

    assert visited == EXPECTED_STAGES

    finished = client.post(f"/api/interviews/{session_id}/finish").get_json()
    assert finished["feedback"]["sessionId"] == session_id
    assert 0 < finished["feedback"]["overallScore"] <= 100

    feedback = client.get(f"/api/interviews/{session_id}/feedback").get_json()
    assert feedback["overallScore"] == finished["feedback"]["overallScore"]

    export = client.get(f"/api/interviews/{session_id}/export").get_json()
    assert export == {"sessionId": session_id, "markdown": "# from node", "source": "node"}
    export_call = next(c for c in node_calls if c["url"].endswith("/api/export/markdown"))
    assert len(export_call["json"]["transcript"]) >= 3 + 2 * len(TURNS)

    event_types = [json.loads(c["data"])["type"] for c in node_calls if c["url"].endswith("/api/events")]
    assert event_types[0] == "session_started"
    assert event_types.count("message_sent") == len(TURNS)
    assert event_types[-1] == "session_finished"


def test_legacy_start_route_still_works_for_the_frontend(client):
    res = client.post("/api/interviews/start", json={"topic": "Trees", "difficulty": "Medium"})
    assert res.status_code == 200
    session_id = res.get_json()["sessionId"]
    assert client.post(f"/api/interviews/{session_id}/mark-review").get_json() == {"success": True}
