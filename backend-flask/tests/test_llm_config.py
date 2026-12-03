import io
import json

import pytest

import llm as llm_module
from llm import LLMClient

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
ALL_VARS = ["LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "LLM_TIMEOUT_SECONDS", "LLM_REASONING_EFFORT",
            "OPENAI_API_KEY", "OPENAI_BASE_URL", "OPENAI_MODEL", "OPENAI_TIMEOUT_SECONDS"]


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ALL_VARS:
        monkeypatch.delenv(name, raising=False)


def test_defaults_to_openai_in_mock_mode():
    client = LLMClient()
    assert client.base_url == "https://api.openai.com/v1"
    assert client.model == "gpt-4o-mini"
    assert client.mock_mode


def test_reads_gemini_settings_from_llm_env_vars(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", GEMINI_URL)
    monkeypatch.setenv("LLM_MODEL", "gemini-test-flash")
    monkeypatch.setenv("LLM_API_KEY", "gemini-key")
    monkeypatch.setenv("LLM_TIMEOUT_SECONDS", "7")
    client = LLMClient()
    assert (client.base_url, client.model, client.api_key, client.timeout) == (GEMINI_URL, "gemini-test-flash", "gemini-key", 7.0)
    assert not client.mock_mode


def test_openai_variable_names_still_work(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-old")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-old")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://proxy.example/v1")
    client = LLMClient()
    assert (client.api_key, client.model, client.base_url) == ("sk-old", "gpt-old", "https://proxy.example/v1")


def test_llm_variables_take_precedence_and_empty_ones_are_ignored(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-old")
    monkeypatch.setenv("LLM_API_KEY", "new-key")
    monkeypatch.setenv("LLM_MODEL", "")  # empty: fall through to OPENAI_MODEL / default
    monkeypatch.setenv("OPENAI_MODEL", "gpt-old")
    client = LLMClient()
    assert client.api_key == "new-key"
    assert client.model == "gpt-old"


def test_request_goes_to_the_configured_provider(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", GEMINI_URL)
    monkeypatch.setenv("LLM_MODEL", "gemini-test-flash")
    monkeypatch.setenv("LLM_API_KEY", "gemini-key")
    seen = {}

    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_urlopen(req, timeout=None):
        seen["url"] = req.full_url
        seen["auth"] = req.get_header("Authorization")
        seen["body"] = json.loads(req.data)
        content = json.dumps({"reply": "Tell me your assumptions.", "next_stage": "clarifying_questions"})
        return _Resp(json.dumps({"choices": [{"message": {"content": content}}]}).encode())

    monkeypatch.setattr(llm_module.urllib.request, "urlopen", fake_urlopen)
    reply, stage = LLMClient().next_reply("problem_introduction", "hi")

    assert seen["url"] == "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"
    assert seen["auth"] == "Bearer gemini-key"
    assert seen["body"]["model"] == "gemini-test-flash"
    assert seen["body"]["response_format"]["type"] == "json_schema"
    assert (reply, stage) == ("Tell me your assumptions.", "clarifying_questions")


def test_reasoning_effort_is_sent_only_when_configured(monkeypatch):
    bodies = []

    class _Resp(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *exc):
            return False

    def fake_urlopen(req, timeout=None):
        bodies.append(json.loads(req.data))
        return _Resp(json.dumps({"choices": [{"message": {"content": "hint"}}]}).encode())

    monkeypatch.setattr(llm_module.urllib.request, "urlopen", fake_urlopen)
    LLMClient(api_key="k").hint("approach_discussion", "Arrays")
    monkeypatch.setenv("LLM_REASONING_EFFORT", "low")
    LLMClient(api_key="k").hint("approach_discussion", "Arrays")

    assert "reasoning_effort" not in bodies[0]
    assert bodies[1]["reasoning_effort"] == "low"
