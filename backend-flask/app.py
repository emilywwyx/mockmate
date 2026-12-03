from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

load_dotenv(Path(__file__).resolve().parent / ".env")

from db import get_connection, init_db  # noqa: E402  (reads MOCKMATE_DB_PATH from .env)
from llm import LLMClient  # noqa: E402
from state_machine import STAGE_MACHINE  # noqa: E402

logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)

llm = LLMClient()  # provider, model and key come from LLM_* / OPENAI_* env vars

NODE_SERVICE_URL = os.getenv("NODE_SERVICE_URL", "http://127.0.0.1:5001").rstrip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

STAGES = list(STAGE_MACHINE.stages)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def friendly_time(value: str | None) -> str:
    if not value:
        return ""
    try:
        return datetime.fromisoformat(value).astimezone().strftime("%I:%M %p").lstrip("0")
    except Exception:
        return value


def friendly_date(value: str | None) -> str:
    if not value:
        return ""
    try:
        return datetime.fromisoformat(value).astimezone().strftime("%b %d, %Y")
    except Exception:
        return value


def parse_minutes_label(minutes: int | None) -> str:
    if not minutes:
        return "0 minutes"
    return f"{minutes} minute" + ("s" if minutes != 1 else "")


# ---------------------------------------------------------------------------
# Events to the Node service (signed webhook)
# ---------------------------------------------------------------------------

def sign_webhook(secret: str, timestamp: str, body: bytes) -> str:
    digest = hmac.new(secret.encode("utf-8"), timestamp.encode("utf-8") + b"." + body, hashlib.sha256)
    return "sha256=" + digest.hexdigest()


def emit_node_event(event_type: str, payload: dict[str, Any]) -> None:
    """Send {type, payload} to the Node service, signed with HMAC-SHA256.

    Event delivery is best effort: a missing secret or an unreachable Node
    service never breaks the interview.
    """
    if not WEBHOOK_SECRET:
        logger.warning("WEBHOOK_SECRET is not set; skipping event %s", event_type)
        return
    body = json.dumps({"type": event_type, "payload": payload}, separators=(",", ":")).encode("utf-8")
    timestamp = str(int(time.time()))
    try:
        requests.post(
            f"{NODE_SERVICE_URL}/api/events",
            data=body,
            headers={
                "Content-Type": "application/json",
                "X-MockMate-Timestamp": timestamp,
                "X-MockMate-Signature": sign_webhook(WEBHOOK_SECRET, timestamp, body),
            },
            timeout=1.5,
        )
    except Exception as exc:
        logger.warning("Could not deliver event %s: %s", event_type, exc)


# ---------------------------------------------------------------------------
# Sessions
# ---------------------------------------------------------------------------

def serialize_message(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "role": row["role"],
        "content": row["content"],
        "timestamp": friendly_time(row["timestamp"]),
    }


def parse_session(row: Any) -> dict[str, Any] | None:
    if row is None:
        return None

    def _json_load(value: Any, default: Any) -> Any:
        if not value:
            return default
        try:
            return json.loads(value)
        except Exception:
            return default

    stage = row["stage"] if STAGE_MACHINE.is_valid(row["stage"]) else STAGE_MACHINE.initial
    return {
        "id": row["id"],
        "topic": row["topic"],
        "difficulty": row["difficulty"],
        "style": row["style"],
        "mode": row["mode"],
        "duration_minutes": row["duration_minutes"],
        "notes": row["notes"] or "",
        "problem": _json_load(row["problem_json"], {}),
        "stage": stage,
        "stage_index": STAGE_MACHINE.index(stage),
        "started_at": row["started_at"],
        "ended_at": row["ended_at"],
        "duration_used_seconds": row["duration_used_seconds"],
        "language": row["language"] or "Python",
        "code_draft": row["code_draft"] or "",
        "status": row["status"] or "In Progress",
        "feedback": _json_load(row["feedback_json"], None),
    }


def all_sessions() -> list[dict[str, Any]]:
    conn = get_connection()
    rows = conn.execute("SELECT * FROM sessions ORDER BY id DESC").fetchall()
    conn.close()
    return [s for s in (parse_session(r) for r in rows) if s]


def compute_remaining_seconds(session: dict[str, Any]) -> int:
    if session.get("ended_at"):
        return max(0, session["duration_minutes"] * 60 - (session.get("duration_used_seconds") or 0))
    started = datetime.fromisoformat(session["started_at"])
    elapsed = int((datetime.now(timezone.utc) - started).total_seconds())
    return max(0, session["duration_minutes"] * 60 - elapsed)


def format_duration_used(session: dict[str, Any]) -> str:
    seconds = session.get("duration_used_seconds")
    if seconds is None:
        seconds = max(0, session["duration_minutes"] * 60 - compute_remaining_seconds(session))
    minutes = max(1, round(seconds / 60)) if seconds > 0 else 0
    return f"{minutes} minute" + ("s" if minutes != 1 else "")


def get_session_with_messages(session_id: int) -> dict[str, Any] | None:
    conn = get_connection()
    session = parse_session(conn.execute("SELECT * FROM sessions WHERE id = ?", (session_id,)).fetchone())
    if not session:
        conn.close()
        return None
    messages = [
        serialize_message(r)
        for r in conn.execute("SELECT * FROM messages WHERE session_id = ? ORDER BY id", (session_id,)).fetchall()
    ]
    conn.close()

    session["messages"] = messages
    session["duration"] = parse_minutes_label(session["duration_minutes"])
    session["remainingSeconds"] = compute_remaining_seconds(session)
    session["durationUsed"] = format_duration_used(session)
    return session


def transcript_of(session: dict[str, Any]) -> list[dict[str, str]]:
    return [{"role": m["role"], "content": m["content"]} for m in session["messages"]]


def add_message(conn: Any, session_id: int, role: str, content: str, timestamp: str | None = None) -> None:
    conn.execute(
        "INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)",
        (session_id, role, content, timestamp or now_iso()),
    )


def turn_response(session: dict[str, Any]) -> dict[str, Any]:
    return {
        "messages": session["messages"],
        "stage": session["stage"],
        "stageIndex": session["stage_index"],
        "problem": session["problem"],
        "remainingSeconds": session["remainingSeconds"],
    }


# ---------------------------------------------------------------------------
# Settings and demo data
# ---------------------------------------------------------------------------

def ensure_settings() -> dict[str, Any]:
    conn = get_connection()
    row = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO settings (id, user_name, user_email, default_duration, default_difficulty, hints_enabled, updated_at) "
            "VALUES (1, ?, ?, ?, ?, ?, ?)",
            ("User Name", "user@email.com", 45, "Medium", 1, now_iso()),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM settings WHERE id = 1").fetchone()
    conn.close()
    return dict(row)


def settings_response(s: dict[str, Any]) -> dict[str, Any]:
    return {
        "userName": s["user_name"],
        "userEmail": s["user_email"],
        "defaultDuration": s["default_duration"],
        "defaultDifficulty": s["default_difficulty"],
        "hintsEnabled": bool(s["hints_enabled"]),
    }


def seed_demo_data() -> None:
    conn = get_connection()
    count = conn.execute("SELECT COUNT(*) AS c FROM sessions").fetchone()["c"]
    if count:
        conn.close()
        return

    demo_payloads = [
        ("Arrays", "Medium", "General SWE", "Practice Mode", 32, "Used prefix sums with a hash map", "Completed"),
        ("Trees", "Hard", "FAANG Style", "Practice Mode", 45, "Discussed BFS with a queue", "Completed"),
        ("Graphs", "Medium", "General SWE", "Practice Mode", 38, "Traversed connected components", "Completed"),
        ("Dynamic Programming", "Hard", "General SWE", "Practice Mode", 50, "Missed base cases at first", "Needs Review"),
        ("Strings", "Easy", "Intern Level", "Practice Mode", 25, "Sliding window solution", "Completed"),
    ]
    terminal = STAGE_MACHINE.terminal
    for topic, difficulty, style, mode, minutes, note, status in demo_payloads:
        problem = llm.choose_problem(topic, difficulty)
        started_at = now_iso()
        cur = conn.execute(
            """
            INSERT INTO sessions
            (topic, difficulty, style, mode, duration_minutes, notes, problem_json,
             stage, stage_index, started_at, ended_at, duration_used_seconds,
             language, code_draft, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                topic, difficulty, style, mode, minutes, note, json.dumps(problem),
                terminal, STAGE_MACHINE.index(terminal), started_at, started_at, minutes * 60,
                "Python", problem.get("starter_templates", {}).get("Python", ""), status,
            ),
        )
        session_id = cur.lastrowid
        for content in llm.opening_messages(problem, mode):
            add_message(conn, session_id, "ai", content, started_at)
        add_message(conn, session_id, "user", note, started_at)
        conn.commit()

        session = get_session_with_messages(session_id)
        if not session:
            continue
        feedback = llm.generate_feedback(session, transcript_of(session), session["code_draft"])
        conn.execute("UPDATE sessions SET feedback_json = ? WHERE id = ?", (json.dumps(feedback), session_id))
        conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.get("/api/health")
def health() -> Any:
    return jsonify({"status": "ok", "llmMode": "mock" if llm.mock_mode else "live", "model": None if llm.mock_mode else llm.model})


@app.get("/api/dashboard")
def dashboard() -> Any:
    sessions = all_sessions()
    completed = [s for s in sessions if s["status"] != "In Progress"]
    topics = sorted({s["topic"] for s in sessions})

    topic_scores: dict[str, list[int]] = {}
    recent = []
    for s in completed:
        score = int((s["feedback"] or {}).get("overallScore", 0))
        topic_scores.setdefault(s["topic"], []).append(score)
        recent.append({
            "id": s["id"],
            "topic": s["topic"],
            "difficulty": s["difficulty"],
            "score": score,
            "date": friendly_date(s["started_at"]),
        })

    progress = []
    weakest_topic = None
    weakest_avg = 101
    for topic, scores in topic_scores.items():
        avg = round(sum(scores) / len(scores))
        progress.append({"topic": topic, "sessions": len(scores), "avgScore": avg})
        if avg < weakest_avg:
            weakest_avg, weakest_topic = avg, topic
    progress.sort(key=lambda x: x["topic"])
    recent = sorted(recent, key=lambda x: x["id"], reverse=True)[:5]

    return jsonify({
        "totalSessions": len(sessions),
        "questionsPracticed": len(sessions) * 2 + 1,
        "topicsCovered": len(topics),
        "weakestTopic": weakest_topic or "N/A",
        "recentSessions": recent,
        "topicProgress": progress,
        "recommendedNextSteps": [
            f"Practice more {weakest_topic}" if weakest_topic else "Practice your weakest topic",
            "Try a harder interview style once you are comfortable",
        ],
    })


@app.get("/api/history")
def history() -> Any:
    sessions = []
    used_seconds = []
    for s in all_sessions():
        sessions.append({
            "id": s["id"],
            "topic": s["topic"],
            "difficulty": s["difficulty"],
            "score": int((s["feedback"] or {}).get("overallScore", 0)),
            "date": friendly_date(s["started_at"]),
            "relativeDate": friendly_date(s["started_at"]),
            "status": s["status"],
            "duration": format_duration_used(s),
        })
        used_seconds.append(s.get("duration_used_seconds") or 0)
    avg = round(sum(s["score"] for s in sessions) / len(sessions)) if sessions else 0
    avg_duration = round(sum(used_seconds) / len(used_seconds) / 60) if used_seconds else 0
    return jsonify({
        "sessions": sessions,
        "averageScore": avg,
        "averageDuration": avg_duration,
        "topicsCovered": len({s["topic"] for s in sessions}),
    })


@app.get("/api/review")
def review() -> Any:
    rows = [s for s in all_sessions() if s["status"] == "Needs Review" or s["feedback"]]
    flagged = []
    categories = {"Edge Cases": 0, "Complexity": 0, "Implementation": 0, "Communication": 0}
    topic_focus: dict[str, list[int]] = {}
    for s in rows:
        feedback = s["feedback"] or {}
        score = int(feedback.get("overallScore", 0))
        topic_focus.setdefault(s["topic"], []).append(score)
        issues = list(feedback.get("improvements", []))[:3]
        lowered = [i.lower() for i in issues]
        if any("edge" in i for i in lowered):
            categories["Edge Cases"] += 1
        if any("complexity" in i for i in lowered):
            categories["Complexity"] += 1
        if any("code" in i or "implementation" in i for i in lowered):
            categories["Implementation"] += 1
        if any("commun" in i for i in lowered):
            categories["Communication"] += 1
        flagged.append({
            "id": s["id"],
            "title": s["problem"].get("title", s["topic"]),
            "topic": s["topic"],
            "difficulty": s["difficulty"],
            "lastAttempt": friendly_date(s["started_at"]),
            "score": score,
            "attempts": 1,
            "issues": issues or ["Needs another focused retry"],
        })
    clusters = []
    for topic, scores in topic_focus.items():
        avg = round(sum(scores) / len(scores))
        clusters.append({"topic": topic, "problemsToReview": len(scores), "avgScore": avg, "needsWork": avg < 75})
    return jsonify({
        "flaggedQuestions": flagged[:10],
        "mistakeCategories": [
            {"category": k, "count": v, "priority": "High" if v >= 4 else "Medium" if v >= 2 else "Low"}
            for k, v in categories.items()
        ],
        "topicClusters": sorted(clusters, key=lambda x: x["avgScore"]),
    })


@app.get("/api/settings")
def get_settings() -> Any:
    return jsonify(settings_response(ensure_settings()))


@app.put("/api/settings")
def update_settings() -> Any:
    payload = request.get_json(force=True) or {}
    ensure_settings()
    conn = get_connection()
    conn.execute(
        "UPDATE settings SET user_name = ?, user_email = ?, default_duration = ?, default_difficulty = ?, "
        "hints_enabled = ?, updated_at = ? WHERE id = 1",
        (
            payload.get("userName", "User Name"),
            payload.get("userEmail", "user@email.com"),
            int(payload.get("defaultDuration", 45)),
            payload.get("defaultDifficulty", "Medium"),
            1 if payload.get("hintsEnabled", True) else 0,
            now_iso(),
        ),
    )
    conn.commit()
    conn.close()
    return jsonify(settings_response(ensure_settings()))


@app.get("/api/stages")
def get_stages() -> Any:
    return jsonify({
        "initial": STAGE_MACHINE.initial,
        "terminal": STAGE_MACHINE.terminal,
        "stages": [
            {
                "id": sid,
                "label": STAGE_MACHINE.labels[sid],
                "next": STAGE_MACHINE.next_stage[sid],
                "allowed": sorted(STAGE_MACHINE.allowed[sid], key=STAGE_MACHINE.index),
            }
            for sid in STAGE_MACHINE.stages
        ],
    })


@app.post("/api/interviews")
@app.post("/api/interviews/start", endpoint="start_interview_legacy")
def create_interview() -> Any:
    payload = request.get_json(force=True) or {}
    topic = payload.get("topic", "Arrays")
    difficulty = payload.get("difficulty", "Medium")
    style = payload.get("style", "General SWE")
    mode = payload.get("mode", "Practice Mode")
    duration_minutes = int(payload.get("durationMinutes", 45))
    notes = payload.get("notes", "") or ""
    language = payload.get("language", "Python")

    problem = llm.choose_problem(topic, difficulty)
    started_at = now_iso()
    initial = STAGE_MACHINE.initial

    conn = get_connection()
    cur = conn.execute(
        """
        INSERT INTO sessions
        (topic, difficulty, style, mode, duration_minutes, notes, problem_json,
         stage, stage_index, started_at, language, code_draft, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            topic, difficulty, style, mode, duration_minutes, notes, json.dumps(problem),
            initial, STAGE_MACHINE.index(initial), started_at, language,
            problem.get("starter_templates", {}).get(language, ""), "In Progress",
        ),
    )
    session_id = cur.lastrowid
    for content in llm.opening_messages(problem, mode):
        add_message(conn, session_id, "ai", content, started_at)
    conn.commit()
    conn.close()

    emit_node_event("session_started", {
        "sessionId": session_id, "topic": topic, "difficulty": difficulty,
        "style": style, "mode": mode, "language": language,
    })
    return jsonify({"sessionId": session_id})


@app.get("/api/interviews/<int:session_id>")
def get_interview(session_id: int) -> Any:
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404
    return jsonify({
        "id": session["id"],
        "topic": session["topic"],
        "difficulty": session["difficulty"],
        "mode": session["mode"],
        "style": session["style"],
        "durationMinutes": session["duration_minutes"],
        "duration": session["duration"],
        "remainingSeconds": session["remainingSeconds"],
        "language": session["language"],
        "codeDraft": session["code_draft"],
        "stage": session["stage"],
        "stageIndex": session["stage_index"],
        "messages": session["messages"],
        "problem": session["problem"],
    })


@app.post("/api/interviews/<int:session_id>/messages")
def interview_message(session_id: int) -> Any:
    payload = request.get_json(force=True) or {}
    content = (payload.get("content") or "").strip()
    code = payload.get("code", "") or ""
    language = payload.get("language", "Python")
    if not content and not code.strip():
        return jsonify({"error": "Empty input"}), 400

    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404

    conn = get_connection()
    if content:
        add_message(conn, session_id, "user", content)
    conn.execute("UPDATE sessions SET code_draft = ?, language = ? WHERE id = ?", (code, language, session_id))
    conn.commit()
    conn.close()

    session = get_session_with_messages(session_id)
    current = session["stage"]
    reply, proposed = llm.next_reply(
        current, content, code=code, language=language,
        session=session, transcript=transcript_of(session), problem=session["problem"],
    )
    next_stage = STAGE_MACHINE.resolve(current, proposed)

    conn = get_connection()
    add_message(conn, session_id, "ai", reply)
    conn.execute(
        "UPDATE sessions SET stage = ?, stage_index = ? WHERE id = ?",
        (next_stage, STAGE_MACHINE.index(next_stage), session_id),
    )
    conn.commit()
    conn.close()

    updated = get_session_with_messages(session_id)
    emit_node_event("message_sent", {
        "sessionId": session_id, "stage": updated["stage"], "previousStage": current,
        "language": language, "messageLength": len(content), "hasCode": bool(code.strip()),
    })
    return jsonify(turn_response(updated))


@app.post("/api/interviews/<int:session_id>/hint")
def interview_hint(session_id: int) -> Any:
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404

    hint = llm.hint(session["stage"], session["topic"], session["problem"], transcript_of(session), session["code_draft"])
    conn = get_connection()
    add_message(conn, session_id, "ai", f"💡 Hint: {hint}")
    conn.commit()
    conn.close()

    updated = get_session_with_messages(session_id)
    emit_node_event("hint_requested", {"sessionId": session_id, "stage": updated["stage"]})
    return jsonify(turn_response(updated))


@app.post("/api/interviews/<int:session_id>/finish")
def finish_interview(session_id: int) -> Any:
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404

    started = datetime.fromisoformat(session["started_at"])
    used_seconds = max(0, int((datetime.now(timezone.utc) - started).total_seconds()))
    conn = get_connection()
    conn.execute(
        "UPDATE sessions SET ended_at = ?, duration_used_seconds = ?, status = ? WHERE id = ?",
        (now_iso(), used_seconds, "Completed", session_id),
    )
    conn.commit()
    conn.close()

    updated = get_session_with_messages(session_id)
    feedback = llm.generate_feedback(updated, transcript_of(updated), updated["code_draft"])
    terminal = STAGE_MACHINE.terminal
    conn = get_connection()
    conn.execute(
        "UPDATE sessions SET feedback_json = ?, stage = ?, stage_index = ? WHERE id = ?",
        (json.dumps(feedback), terminal, STAGE_MACHINE.index(terminal), session_id),
    )
    conn.commit()
    conn.close()

    emit_node_event("session_finished", {
        "sessionId": session_id, "topic": updated["topic"], "difficulty": updated["difficulty"],
        "score": feedback.get("overallScore", 0),
    })
    return jsonify({"feedback": feedback, "sessionId": session_id})


@app.get("/api/interviews/<int:session_id>/feedback")
def get_feedback(session_id: int) -> Any:
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404
    feedback = session.get("feedback")
    if not feedback:
        feedback = llm.generate_feedback(session, transcript_of(session), session["code_draft"])
        conn = get_connection()
        conn.execute("UPDATE sessions SET feedback_json = ? WHERE id = ?", (json.dumps(feedback), session_id))
        conn.commit()
        conn.close()
    return jsonify(feedback)


@app.post("/api/interviews/<int:session_id>/mark-review")
def mark_review(session_id: int) -> Any:
    conn = get_connection()
    cur = conn.execute("UPDATE sessions SET status = 'Needs Review' WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()
    if cur.rowcount == 0:
        return jsonify({"error": "Session not found"}), 404
    return jsonify({"success": True})


def local_markdown(session: dict[str, Any]) -> str:
    lines = [
        "# MockMate Session Export", "",
        f"- Topic: {session['topic']}",
        f"- Difficulty: {session['difficulty']}",
        f"- Style: {session['style']}",
        f"- Mode: {session['mode']}",
        f"- Exported At: {now_iso()}", "",
        "## Transcript", "",
    ]
    for m in session["messages"]:
        lines += [f"**{'Interviewer' if m['role'] == 'ai' else 'Candidate'}:** {m['content']}", ""]
    lines += ["## Latest Code Draft", "", "```", session["code_draft"] or "// No code submitted", "```"]
    return "\n".join(lines)


@app.get("/api/interviews/<int:session_id>/export")
def export_interview(session_id: int) -> Any:
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({"error": "Session not found"}), 404

    try:
        response = requests.post(
            f"{NODE_SERVICE_URL}/api/export/markdown",
            json={
                "session": {k: session[k] for k in ("id", "topic", "difficulty", "style", "mode")},
                "transcript": transcript_of(session),
                "code": session["code_draft"],
            },
            timeout=3,
        )
        response.raise_for_status()
        markdown = response.json()["markdown"]
        source = "node"
    except Exception as exc:
        logger.warning("Node export failed, exporting locally: %s", exc)
        markdown = local_markdown(session)
        source = "local"
    return jsonify({"sessionId": session_id, "markdown": markdown, "source": source})


@app.get("/api/stats/overview")
def stats_overview() -> Any:
    rows = all_sessions()
    completed = [r for r in rows if r["status"] != "In Progress"]
    avg_score = 0
    if completed:
        avg_score = round(sum(int((r["feedback"] or {}).get("overallScore", 0)) for r in completed) / len(completed))
    return jsonify({"totalSessions": len(rows), "completedSessions": len(completed), "averageScore": avg_score})


def bootstrap() -> None:
    init_db()
    ensure_settings()
    if os.getenv("MOCKMATE_SKIP_SEED") != "1":
        seed_demo_data()


bootstrap()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    app.run(host="0.0.0.0", port=5000, debug=True)
