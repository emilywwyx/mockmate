from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("MOCKMATE_DB_PATH") or BASE_DIR / "interview_coder_ai.db")


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS settings (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            user_name TEXT NOT NULL,
            user_email TEXT NOT NULL,
            default_duration INTEGER NOT NULL,
            default_difficulty TEXT NOT NULL,
            hints_enabled INTEGER NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL,
            style TEXT NOT NULL,
            mode TEXT NOT NULL,
            duration_minutes INTEGER NOT NULL,
            notes TEXT,
            problem_json TEXT NOT NULL,
            stage TEXT NOT NULL,
            stage_index INTEGER NOT NULL,
            started_at TEXT NOT NULL,
            ended_at TEXT,
            duration_used_seconds INTEGER,
            language TEXT NOT NULL,
            code_draft TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'In Progress',
            feedback_json TEXT
        )
        """
    )

    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions (id)
        )
        """
    )

    conn.commit()
    conn.close()


def dict_from_row(row: sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    return {key: row[key] for key in row.keys()}


def parse_session(row: sqlite3.Row | None) -> dict[str, Any] | None:
    data = dict_from_row(row)
    if not data:
        return None

    try:
        data["problem"] = json.loads(data.pop("problem_json"))
    except Exception:
        data["problem"] = {}

    if data.get("feedback_json"):
        try:
            data["feedback"] = json.loads(data["feedback_json"])
        except Exception:
            data["feedback"] = None
    else:
        data["feedback"] = None

    return data