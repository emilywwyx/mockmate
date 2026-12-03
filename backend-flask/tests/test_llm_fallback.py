import io
import json
import socket
import urllib.error

import pytest

import app as app_module
import llm as llm_module
from llm import LLMClient
from sample_data import DEFAULT_PROBLEM

SESSION = {
    "id": 1, "topic": "Arrays", "difficulty": "Easy", "duration": "30 minutes",
    "durationUsed": "5 minutes", "started_at": "2026-12-03T10:00:00+00:00", "problem": DEFAULT_PROBLEM,
}
TRANSCRIPT = [{"role": "ai", "content": "Hello"}, {"role": "user", "content": "Can the input be empty?"}]


def _raiser(exc):
    def fake_urlopen(req, timeout=None):
        raise exc
    return fake_urlopen


class _Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _openai_reply(content):
    return _Response(json.dumps({"choices": [{"message": {"content": content}}]}).encode())


FAILURES = [
    pytest.param(socket.timeout("timed out"), id="socket-timeout"),
    pytest.param(TimeoutError("timed out"), id="timeout-error"),
    pytest.param(urllib.error.URLError("connection refused"), id="connection-error"),
    pytest.param(urllib.error.HTTPError("u", 500, "Server Error", {}, io.BytesIO(b"boom")), id="http-500"),
]


def test_default_timeout_is_ten_seconds(monkeypatch):
    monkeypatch.delenv("OPENAI_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)
    assert LLMClient(api_key="k").timeout == 10.0


@pytest.mark.parametrize("failure", FAILURES)
def test_next_reply_falls_back_to_mock(monkeypatch, failure):
    client = LLMClient(api_key="sk-test")
    monkeypatch.setattr(llm_module.urllib.request, "urlopen", _raiser(failure))

    got = client.next_reply("clarifying_questions", "Can the input be empty?", problem=DEFAULT_PROBLEM, transcript=TRANSCRIPT)
    expected = client._mock_next_reply("clarifying_questions", "Can the input be empty?", "", problem=DEFAULT_PROBLEM, transcript=TRANSCRIPT)
    assert got == expected


@pytest.mark.parametrize("failure", FAILURES)
def test_hint_and_feedback_fall_back_to_mock(monkeypatch, failure):
    client = LLMClient(api_key="sk-test")
    monkeypatch.setattr(llm_module.urllib.request, "urlopen", _raiser(failure))

    assert client.hint("approach_discussion", "Arrays", DEFAULT_PROBLEM) == client._mock_hint("approach_discussion", "Arrays", DEFAULT_PROBLEM)
    assert client.generate_feedback(SESSION, TRANSCRIPT) == client._mock_feedback(SESSION, TRANSCRIPT)


def test_request_uses_structured_output_and_ten_second_timeout(monkeypatch):
    seen = {}

    def fake_urlopen(req, timeout=None):
        seen["timeout"] = timeout
        seen["body"] = json.loads(req.data)
        return _openai_reply(json.dumps({"reply": "Good question. Assume it can be empty.", "next_stage": "approach_discussion"}))

    monkeypatch.delenv("OPENAI_TIMEOUT_SECONDS", raising=False)
    monkeypatch.delenv("LLM_TIMEOUT_SECONDS", raising=False)
    monkeypatch.setattr(llm_module.urllib.request, "urlopen", fake_urlopen)
    reply, stage = LLMClient(api_key="sk-test").next_reply("clarifying_questions", "Can the input be empty?", problem=DEFAULT_PROBLEM)

    assert (reply, stage) == ("Good question. Assume it can be empty.", "approach_discussion")
    assert seen["timeout"] == 10.0
    fmt = seen["body"]["response_format"]
    assert fmt["type"] == "json_schema"
    assert fmt["json_schema"]["strict"] is True
    assert fmt["json_schema"]["schema"]["properties"]["next_stage"]["enum"] == llm_module.STAGES


def test_feedback_request_uses_feedback_schema(monkeypatch):
    seen = {}
    content = {
        "overallScore": 81, "communicationScore": 80, "problemSolvingScore": 82, "technicalScore": 79,
        "strengths": ["a"], "improvements": ["b"], "missedEdgeCases": ["c"], "suggestedTopics": ["d"],
        "communicationFeedback": "e", "problemSolvingFeedback": "f",
    }

    def fake_urlopen(req, timeout=None):
        seen["body"] = json.loads(req.data)
        return _openai_reply(json.dumps(content))

    monkeypatch.setattr(llm_module.urllib.request, "urlopen", fake_urlopen)
    feedback = LLMClient(api_key="sk-test").generate_feedback(SESSION, TRANSCRIPT)

    assert seen["body"]["response_format"]["json_schema"]["name"] == "interview_feedback"
    assert feedback["overallScore"] == 81
    assert feedback["date"] == "2026-12-03"


def test_safe_json_loads_is_the_last_resort(monkeypatch):
    wrapped = 'Sure! {"reply": "Walk me through it.", "next_stage": "approach_discussion"} Hope that helps.'
    monkeypatch.setattr(llm_module.urllib.request, "urlopen", lambda req, timeout=None: _openai_reply(wrapped))
    assert LLMClient(api_key="sk-test").next_reply("clarifying_questions", "ok?") == ("Walk me through it.", "approach_discussion")


def test_stage_outside_allowed_transitions_is_not_taken(monkeypatch):
    content = json.dumps({"reply": "Let's wrap up.", "next_stage": "final_feedback"})
    monkeypatch.setattr(llm_module.urllib.request, "urlopen", lambda req, timeout=None: _openai_reply(content))
    assert LLMClient(api_key="sk-test").next_reply("problem_introduction", "hi") == ("Let's wrap up.", "problem_introduction")


def test_unparseable_reply_falls_back_to_mock(monkeypatch):
    monkeypatch.setattr(llm_module.urllib.request, "urlopen", lambda req, timeout=None: _openai_reply("not json at all"))
    client = LLMClient(api_key="sk-test")
    assert client.next_reply("coding_discussion", "done", code="x = 1") == client._mock_next_reply("coding_discussion", "done", "x = 1")


def test_interview_keeps_going_when_openai_times_out(client, monkeypatch):
    monkeypatch.setattr(app_module.llm, "api_key", "sk-test")
    monkeypatch.setattr(llm_module.urllib.request, "urlopen", _raiser(socket.timeout("timed out")))

    session_id = client.post("/api/interviews", json={"topic": "Arrays"}).get_json()["sessionId"]
    turn = client.post(f"/api/interviews/{session_id}/messages", json={"content": "Can the input be empty?"})
    assert turn.status_code == 200
    assert turn.get_json()["stage"] == "approach_discussion"
    assert client.post(f"/api/interviews/{session_id}/hint").status_code == 200
    finished = client.post(f"/api/interviews/{session_id}/finish")
    assert finished.status_code == 200
    assert finished.get_json()["feedback"]["overallScore"] > 0
