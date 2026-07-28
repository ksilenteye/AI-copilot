"""Structured session storage backed by SQLite.

Persists sessions and interactions (code generations, and later reviews/fixes)
so the copilot has a durable, queryable record of past work.
"""

import sqlite3
import uuid
from datetime import datetime, timezone

from app.config import DATA_DIR, SQLITE_PATH

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    id         TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS interactions (
    id          TEXT PRIMARY KEY,
    session_id  TEXT NOT NULL,
    kind        TEXT NOT NULL,
    prompt      TEXT NOT NULL,
    language    TEXT,
    code        TEXT,
    explanation TEXT,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (session_id) REFERENCES sessions(id)
);

CREATE INDEX IF NOT EXISTS idx_interactions_session
    ON interactions(session_id, created_at);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(SQLITE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create tables if they do not yet exist. Safe to call on every startup."""
    with _connect() as conn:
        conn.executescript(_SCHEMA)


def ensure_session(session_id: str | None = None) -> str:
    """Return an existing session id, or create a new session and return its id."""
    with _connect() as conn:
        if session_id:
            row = conn.execute(
                "SELECT id FROM sessions WHERE id = ?", (session_id,)
            ).fetchone()
            if row:
                return session_id
            conn.execute(
                "INSERT INTO sessions (id, created_at) VALUES (?, ?)",
                (session_id, _now()),
            )
            return session_id

        new_id = str(uuid.uuid4())
        conn.execute(
            "INSERT INTO sessions (id, created_at) VALUES (?, ?)",
            (new_id, _now()),
        )
        return new_id


def add_interaction(
    session_id: str,
    kind: str,
    prompt: str,
    language: str | None = None,
    code: str | None = None,
    explanation: str | None = None,
) -> str:
    """Insert an interaction row and return its generated id."""
    interaction_id = str(uuid.uuid4())
    with _connect() as conn:
        conn.execute(
            """
            INSERT INTO interactions
                (id, session_id, kind, prompt, language, code, explanation, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                interaction_id,
                session_id,
                kind,
                prompt,
                language,
                code,
                explanation,
                _now(),
            ),
        )
    return interaction_id


def get_history(session_id: str, limit: int = 50) -> list[dict]:
    """Return interactions for a session, newest first."""
    with _connect() as conn:
        rows = conn.execute(
            """
            SELECT * FROM interactions
            WHERE session_id = ?
            ORDER BY created_at DESC
            LIMIT ?
            """,
            (session_id, limit),
        ).fetchall()
    return [dict(r) for r in rows]


def get_interactions_by_ids(ids: list[str]) -> dict[str, dict]:
    """Fetch interactions by id, returned as a mapping id -> row dict."""
    if not ids:
        return {}
    placeholders = ",".join("?" for _ in ids)
    with _connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM interactions WHERE id IN ({placeholders})",
            ids,
        ).fetchall()
    return {r["id"]: dict(r) for r in rows}
