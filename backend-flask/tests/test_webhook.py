import hashlib
import hmac
import json
import time

import app as app_module


def test_events_are_signed_with_hmac_sha256(client, node_calls):
    client.post("/api/interviews", json={"topic": "Arrays"})
    call = next(c for c in node_calls if c["url"].endswith("/api/events"))

    body = call["data"]
    timestamp = call["headers"]["X-MockMate-Timestamp"]
    expected = "sha256=" + hmac.new(b"test-secret", timestamp.encode() + b"." + body, hashlib.sha256).hexdigest()
    assert call["headers"]["X-MockMate-Signature"] == expected
    assert abs(int(timestamp) - time.time()) < 60

    event = json.loads(body)
    assert event["type"] == "session_started"
    assert event["payload"]["topic"] == "Arrays"


def test_no_events_without_secret(client, node_calls, monkeypatch):
    monkeypatch.setattr(app_module, "WEBHOOK_SECRET", "")
    client.post("/api/interviews", json={"topic": "Arrays"})
    assert not [c for c in node_calls if c["url"].endswith("/api/events")]


def test_export_falls_back_to_local_markdown_when_node_is_down(client, monkeypatch):
    def down(url, **kwargs):
        raise ConnectionError("node is down")

    session_id = client.post("/api/interviews", json={"topic": "Arrays"}).get_json()["sessionId"]
    monkeypatch.setattr(app_module.requests, "post", down)
    data = client.get(f"/api/interviews/{session_id}/export").get_json()
    assert data["source"] == "local"
    assert data["markdown"].startswith("# MockMate Session Export")
