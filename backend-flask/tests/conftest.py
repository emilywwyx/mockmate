import os
import sys
import tempfile
from pathlib import Path

import pytest

# Configure the app before it is imported: a throwaway database, no demo
# seeding, no LLM key (mock interviewer) and a known webhook secret.
_TMP = Path(tempfile.mkdtemp(prefix="mockmate-tests-"))
os.environ["MOCKMATE_DB_PATH"] = str(_TMP / "test.db")
os.environ["MOCKMATE_SKIP_SEED"] = "1"
# Empty values (not unset) so load_dotenv cannot fill them from a real .env.
for _name in ("LLM_API_KEY", "OPENAI_API_KEY", "LLM_BASE_URL", "OPENAI_BASE_URL", "LLM_MODEL", "OPENAI_MODEL", "LLM_REASONING_EFFORT"):
    os.environ[_name] = ""
os.environ["WEBHOOK_SECRET"] = "test-secret"
os.environ["NODE_SERVICE_URL"] = "http://node.invalid"

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as app_module  # noqa: E402


class _FakeResponse:
    def __init__(self, data=None, status=200):
        self._data = data or {}
        self.status_code = status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self._data


@pytest.fixture
def node_calls(monkeypatch):
    """Record calls the Flask app makes to the Node service instead of sending them."""
    calls = []

    def fake_post(url, **kwargs):
        calls.append({"url": url, **kwargs})
        if url.endswith("/api/export/markdown"):
            return _FakeResponse({"markdown": "# from node"})
        return _FakeResponse({"accepted": True}, status=202)

    monkeypatch.setattr(app_module.requests, "post", fake_post)
    return calls


@pytest.fixture
def client(node_calls):
    app_module.app.config["TESTING"] = True
    with app_module.app.test_client() as c:
        yield c
