from __future__ import annotations

import json
import os

import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS

from db import get_connection, init_db, parse_session
from llm import LLMClient, NEXT_STAGE, STAGES

load_dotenv(Path(__file__).resolve().parent / '.env')

app = Flask(__name__)
CORS(app)
init_db()
llm = LLMClient(api_key=os.getenv('OPENAI_API_KEY'))


NODE_SERVICE_URL = os.getenv('NODE_SERVICE_URL', 'http://127.0.0.1:5001')


def emit_node_event(event_type: str, payload: dict[str, Any]) -> None:
    body = json.dumps({'eventType': event_type, **payload}).encode('utf-8')
    req = urllib.request.Request(
        f"{NODE_SERVICE_URL.rstrip('/')}/api/events",
        data=body,
        headers={'Content-Type': 'application/json'},
        method='POST',
    )
    try:
        urllib.request.urlopen(req, timeout=2).read()
    except Exception:
        pass



def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_minutes_label(minutes: int) -> str:
    return f'{minutes} minutes'


def friendly_time(timestamp: str) -> str:
    dt = datetime.fromisoformat(timestamp)
    return dt.astimezone().strftime('%I:%M %p').lstrip('0')


def ensure_settings() -> dict[str, Any]:
    conn = get_connection()
    row = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
    if row is None:
        conn.execute(
            'INSERT INTO settings (id, user_name, user_email, default_duration, default_difficulty, hints_enabled, updated_at) VALUES (1, ?, ?, ?, ?, ?, ?)',
            ('Emily Wang', 'emilywang2027@email.com', 45, 'Medium', 1, now_iso()),
        )
        conn.commit()
        row = conn.execute('SELECT * FROM settings WHERE id = 1').fetchone()
    conn.close()
    return dict(row)


def serialize_message(row: Any) -> dict[str, Any]:
    return {'id': row['id'], 'role': row['role'], 'content': row['content'], 'timestamp': friendly_time(row['timestamp'])}


def get_session_with_messages(session_id: int) -> dict[str, Any] | None:
    conn = get_connection()
    session = parse_session(conn.execute('SELECT * FROM sessions WHERE id = ?', (session_id,)).fetchone())
    if not session:
        conn.close()
        return None
    messages = [serialize_message(r) for r in conn.execute('SELECT * FROM messages WHERE session_id = ? ORDER BY id', (session_id,)).fetchall()]
    conn.close()
    session['messages'] = messages
    session['duration'] = parse_minutes_label(session['duration_minutes'])
    session['remainingSeconds'] = compute_remaining_seconds(session)
    session['durationUsed'] = format_duration_used(session)
    return session


def compute_remaining_seconds(session: dict[str, Any]) -> int:
    if session.get('ended_at'):
        return max(0, session['duration_minutes'] * 60 - (session.get('duration_used_seconds') or 0))
    started = datetime.fromisoformat(session['started_at'])
    elapsed = int((datetime.now(timezone.utc) - started).total_seconds())
    return max(0, session['duration_minutes'] * 60 - elapsed)


def format_duration_used(session: dict[str, Any]) -> str:
    seconds = session.get('duration_used_seconds')
    if seconds is None:
        seconds = max(0, session['duration_minutes'] * 60 - compute_remaining_seconds(session))
    minutes = max(1, round(seconds / 60)) if seconds > 0 else 0
    return f'{minutes} minute' + ('s' if minutes != 1 else '')


def seed_demo_data() -> None:
    conn = get_connection()
    count = conn.execute('SELECT COUNT(*) AS c FROM sessions').fetchone()['c']
    if count:
        conn.close()
        return
    settings = ensure_settings()
    demo_payloads = [
        ('Arrays', 'Medium', 'General SWE', 'Practice Mode', 32, 'Used prefix sums with a hash map', 'Completed'),
        ('Trees', 'Hard', 'FAANG Style', 'Practice Mode', 45, 'Discussed BFS with a queue', 'Completed'),
        ('Graphs', 'Medium', 'General SWE', 'Practice Mode', 38, 'Traversed connected components', 'Completed'),
        ('Dynamic Programming', 'Hard', 'General SWE', 'Practice Mode', 50, 'Missed base cases at first', 'Needs Review'),
        ('Strings', 'Easy', 'Intern Level', 'Practice Mode', 25, 'Sliding window solution', 'Completed'),
    ]
    for topic, difficulty, style, mode, minutes, note, status in demo_payloads:
        problem = llm.choose_problem(topic, difficulty)
        started_at = now_iso()
        cur = conn.execute(
            '''INSERT INTO sessions (topic, difficulty, style, mode, duration_minutes, notes, problem_json, stage, stage_index, started_at, ended_at, duration_used_seconds, language, code_draft, status)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (topic, difficulty, style, mode, minutes, note, json.dumps(problem), 'final_feedback', 5, started_at, started_at, minutes * 60, 'Python', problem['starter_templates']['Python'], status),
        )
        session_id = cur.lastrowid
        openings = llm.opening_messages(problem, mode)
        for content in openings:
            conn.execute('INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)', (session_id, 'ai', content, started_at))
        conn.execute('INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)', (session_id, 'user', note, started_at))
        session = get_session_with_messages(session_id)
        feedback = llm.generate_feedback(session, [{'role': m['role'], 'content': m['content']} for m in session['messages']], session['code_draft'])
        conn.execute('UPDATE sessions SET feedback_json = ? WHERE id = ?', (json.dumps(feedback), session_id))
    conn.commit()
    conn.close()


ensure_settings()
seed_demo_data()


@app.get('/api/dashboard')
def dashboard() -> Any:
    ensure_settings()
    conn = get_connection()
    sessions = [parse_session(r) for r in conn.execute('SELECT * FROM sessions ORDER BY id DESC').fetchall()]
    conn.close()
    completed = [s for s in sessions if s['status'] != 'In Progress']
    total_sessions = len(sessions)
    questions_practiced = len(sessions) * 2 + 1
    topics = sorted({s['topic'] for s in sessions})
    topic_scores: dict[str, list[int]] = {}
    recent = []
    weakest_topic = None
    weakest_avg = 101
    for s in completed:
        feedback = s['feedback'] or {}
        score = int(feedback.get('overallScore', 0))
        topic_scores.setdefault(s['topic'], []).append(score)
        recent.append({
            'id': s['id'],
            'topic': s['topic'],
            'difficulty': s['difficulty'],
            'score': score,
            'date': datetime.fromisoformat(s['started_at']).astimezone().strftime('%b %d, %Y'),
        })
    progress = []
    for topic, scores in topic_scores.items():
        avg = round(sum(scores) / len(scores))
        progress.append({'topic': topic, 'sessions': len(scores), 'avgScore': avg})
        if avg < weakest_avg:
            weakest_avg = avg
            weakest_topic = topic
    progress.sort(key=lambda x: x['topic'])
    recent = sorted(recent, key=lambda x: x['id'], reverse=True)[:5]
    return jsonify({
        'totalSessions': total_sessions,
        'questionsPracticed': questions_practiced,
        'topicsCovered': len(topics),
        'weakestTopic': weakest_topic or 'N/A',
        'recentSessions': recent,
        'topicProgress': progress,
        'recommendedNextSteps': [
            f'Practice more {weakest_topic}' if weakest_topic else 'Practice your weakest topic',
            'Try a harder interview style once you are comfortable',
        ],
    })


@app.get('/api/history')
def history() -> Any:
    conn = get_connection()
    rows = [parse_session(r) for r in conn.execute('SELECT * FROM sessions ORDER BY id DESC').fetchall()]
    conn.close()
    sessions = []
    used_seconds = []
    for s in rows:
        feedback = s['feedback'] or {}
        sessions.append({
            'id': s['id'],
            'topic': s['topic'],
            'difficulty': s['difficulty'],
            'score': int(feedback.get('overallScore', 0)),
            'date': datetime.fromisoformat(s['started_at']).astimezone().strftime('%b %d, %Y'),
            'relativeDate': datetime.fromisoformat(s['started_at']).astimezone().strftime('%b %d, %Y'),
            'status': s['status'],
            'duration': format_duration_used(s),
        })
        used_seconds.append(s.get('duration_used_seconds') or 0)
    avg = round(sum(s['score'] for s in sessions) / len(sessions)) if sessions else 0
    avg_duration = round(sum(used_seconds) / max(1, len(used_seconds)) / 60) if used_seconds else 0
    return jsonify({'sessions': sessions, 'averageScore': avg, 'averageDuration': avg_duration, 'topicsCovered': len({s['topic'] for s in sessions})})


@app.get('/api/review')
def review() -> Any:
    conn = get_connection()
    rows = [parse_session(r) for r in conn.execute("SELECT * FROM sessions WHERE status = 'Needs Review' OR feedback_json IS NOT NULL ORDER BY id DESC").fetchall()]
    conn.close()
    flagged = []
    categories: dict[str, int] = {'Edge Cases': 0, 'Complexity': 0, 'Implementation': 0, 'Communication': 0}
    topic_focus: dict[str, list[int]] = {}
    for s in rows:
        feedback = s['feedback'] or {}
        score = int(feedback.get('overallScore', 0))
        topic_focus.setdefault(s['topic'], []).append(score)
        issues = feedback.get('improvements', [])[:3]
        if any('edge' in issue.lower() for issue in issues):
            categories['Edge Cases'] += 1
        if any('complexity' in issue.lower() for issue in issues):
            categories['Complexity'] += 1
        if any('code' in issue.lower() or 'implementation' in issue.lower() for issue in issues):
            categories['Implementation'] += 1
        if any('commun' in issue.lower() for issue in issues):
            categories['Communication'] += 1
        flagged.append({
            'id': s['id'],
            'title': s['problem']['title'],
            'topic': s['topic'],
            'difficulty': s['difficulty'],
            'lastAttempt': datetime.fromisoformat(s['started_at']).astimezone().strftime('%b %d, %Y'),
            'score': score,
            'attempts': 1,
            'issues': issues or ['Needs another focused retry'],
        })
    topic_clusters = []
    for topic, scores in topic_focus.items():
        avg = round(sum(scores) / len(scores))
        topic_clusters.append({'topic': topic, 'problemsToReview': len(scores), 'avgScore': avg, 'needsWork': avg < 75})
    return jsonify({
        'flaggedQuestions': flagged[:10],
        'mistakeCategories': [{'category': k, 'count': v, 'priority': 'High' if v >= 4 else 'Medium' if v >= 2 else 'Low'} for k, v in categories.items()],
        'topicClusters': sorted(topic_clusters, key=lambda x: x['avgScore']),
    })


@app.get('/api/settings')
def get_settings() -> Any:
    s = ensure_settings()
    return jsonify({
        'userName': s['user_name'],
        'userEmail': s['user_email'],
        'defaultDuration': s['default_duration'],
        'defaultDifficulty': s['default_difficulty'],
        'hintsEnabled': bool(s['hints_enabled']),
    })


@app.put('/api/settings')
def update_settings() -> Any:
    payload = request.get_json(force=True)
    conn = get_connection()
    conn.execute(
        'UPDATE settings SET user_name = ?, user_email = ?, default_duration = ?, default_difficulty = ?, hints_enabled = ?, updated_at = ? WHERE id = 1',
        (
            payload.get('userName', 'User Name'),
            payload.get('userEmail', 'user@email.com'),
            int(payload.get('defaultDuration', 45)),
            payload.get('defaultDifficulty', 'Medium'),
            1 if payload.get('hintsEnabled', True) else 0,
            now_iso(),
        ),
    )
    conn.commit()
    conn.close()
    return get_settings()


@app.post('/api/interviews/start')
def start_interview() -> Any:
    payload = request.get_json(force=True)
    topic = payload.get('topic', 'Arrays')
    difficulty = payload.get('difficulty', 'Medium')
    style = payload.get('style', 'General SWE')
    mode = payload.get('mode', 'Practice Mode')
    duration_minutes = int(payload.get('durationMinutes', 45))
    notes = payload.get('notes', '')
    language = payload.get('language', 'Python')
    problem = llm.choose_problem(topic, difficulty)
    started_at = now_iso()

    conn = get_connection()
    cur = conn.execute(
        '''INSERT INTO sessions (topic, difficulty, style, mode, duration_minutes, notes, problem_json, stage, stage_index, started_at, language, code_draft, status)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
        (topic, difficulty, style, mode, duration_minutes, notes, json.dumps(problem), 'problem_introduction', 0, started_at, language, problem['starter_templates'].get(language, ''), 'In Progress'),
    )
    session_id = cur.lastrowid
    for content in llm.opening_messages(problem, mode):
        conn.execute('INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)', (session_id, 'ai', content, started_at))
    conn.commit()
    conn.close()
    emit_node_event('session_started', {'sessionId': session_id, 'topic': topic, 'difficulty': difficulty, 'language': language})
    return jsonify({'sessionId': session_id})


@app.get('/api/interviews/<int:session_id>')
def get_interview(session_id: int) -> Any:
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    return jsonify({
        'id': session['id'],
        'topic': session['topic'],
        'difficulty': session['difficulty'],
        'mode': session['mode'],
        'style': session['style'],
        'durationMinutes': session['duration_minutes'],
        'duration': session['duration'],
        'remainingSeconds': session['remainingSeconds'],
        'language': session['language'],
        'codeDraft': session['code_draft'],
        'stage': session['stage'],
        'stageIndex': session['stage_index'],
        'messages': session['messages'],
        'problem': session['problem'],
    })


@app.post('/api/interviews/<int:session_id>/messages')
def interview_message(session_id: int) -> Any:
    payload = request.get_json(force=True)
    content = (payload.get('content') or '').strip()
    code = payload.get('code', '')
    language = payload.get('language', 'Python')
    if not content and not code.strip():
        return jsonify({'error': 'Empty input'}), 400
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404

    now = now_iso()
    conn = get_connection()
    if content:
        conn.execute('INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)', (session_id, 'user', content, now))
    conn.execute('UPDATE sessions SET code_draft = ?, language = ? WHERE id = ?', (code, language, session_id))
    conn.commit()
    conn.close()
    session = get_session_with_messages(session_id)
    transcript = [{'role': m['role'], 'content': m['content']} for m in session['messages']]
    reply, next_stage = llm.next_reply(session['stage'], content, code=code, language=language, session=session, transcript=transcript, problem=session['problem'])
    new_stage_index = STAGES.index(next_stage)
    conn = get_connection()
    conn.execute('INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)', (session_id, 'ai', reply, now_iso()))
    conn.execute('UPDATE sessions SET stage = ?, stage_index = ?, code_draft = ?, language = ? WHERE id = ?', (next_stage, new_stage_index, code, language, session_id))
    conn.commit()
    conn.close()
    updated = get_session_with_messages(session_id)
    emit_node_event('message_sent', {'sessionId': session_id, 'stage': updated['stage'], 'language': language, 'messageLength': len(content), 'hasCode': bool(code.strip())})
    return jsonify({'messages': updated['messages'], 'stage': updated['stage'], 'stageIndex': updated['stage_index'], 'problem': updated['problem'], 'remainingSeconds': updated['remainingSeconds']})


@app.post('/api/interviews/<int:session_id>/hint')
def interview_hint(session_id: int) -> Any:
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    hint = llm.hint(session['stage'], session['topic'], session['problem'], [{'role': m['role'], 'content': m['content']} for m in session['messages']], session['code_draft'])
    conn = get_connection()
    conn.execute('INSERT INTO messages (session_id, role, content, timestamp) VALUES (?, ?, ?, ?)', (session_id, 'ai', f'💡 Hint: {hint}', now_iso()))
    conn.commit()
    conn.close()
    updated = get_session_with_messages(session_id)
    emit_node_event('message_sent', {'sessionId': session_id, 'stage': updated['stage'], 'language': language, 'messageLength': len(content), 'hasCode': bool(code.strip())})
    return jsonify({'messages': updated['messages'], 'stage': updated['stage'], 'stageIndex': updated['stage_index'], 'problem': updated['problem'], 'remainingSeconds': updated['remainingSeconds']})


@app.post('/api/interviews/<int:session_id>/finish')
def finish_interview(session_id: int) -> Any:
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    ended_at = now_iso()
    started = datetime.fromisoformat(session['started_at'])
    used_seconds = max(0, int((datetime.now(timezone.utc) - started).total_seconds()))
    conn = get_connection()
    conn.execute('UPDATE sessions SET ended_at = ?, duration_used_seconds = ?, status = ? WHERE id = ?', (ended_at, used_seconds, 'Completed', session_id))
    conn.commit()
    conn.close()
    updated = get_session_with_messages(session_id)
    feedback = llm.generate_feedback(updated, [{'role': m['role'], 'content': m['content']} for m in updated['messages']], updated['code_draft'])
    conn = get_connection()
    conn.execute('UPDATE sessions SET feedback_json = ?, stage = ?, stage_index = ?, status = ? WHERE id = ?', (json.dumps(feedback), 'final_feedback', 5, 'Completed', session_id))
    conn.commit()
    conn.close()
    emit_node_event('session_finished', {'sessionId': session_id, 'topic': updated['topic'], 'difficulty': updated['difficulty'], 'score': feedback.get('overallScore', 0)})
    return jsonify({'feedback': feedback, 'sessionId': session_id})


@app.get('/api/interviews/<int:session_id>/feedback')
def get_feedback(session_id: int) -> Any:
    session = get_session_with_messages(session_id)
    if not session:
        return jsonify({'error': 'Session not found'}), 404
    feedback = session.get('feedback')
    if not feedback:
        feedback = llm.generate_feedback(session, [{'role': m['role'], 'content': m['content']} for m in session['messages']], session['code_draft'])
        conn = get_connection()
        conn.execute('UPDATE sessions SET feedback_json = ? WHERE id = ?', (json.dumps(feedback), session_id))
        conn.commit()
        conn.close()
    return jsonify(feedback)


@app.post('/api/interviews/<int:session_id>/mark-review')
def mark_review(session_id: int) -> Any:
    conn = get_connection()
    conn.execute("UPDATE sessions SET status = 'Needs Review' WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()
    return jsonify({'success': True})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
