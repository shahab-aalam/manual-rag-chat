"""SQLite persistence for chat sessions, messages, and uploaded document metadata."""
import json
import logging
import os
import sqlite3
from contextlib import contextmanager

from .config import SQLITE_DB_PATH

logger = logging.getLogger(__name__)


def _connect():
    os.makedirs(os.path.dirname(SQLITE_DB_PATH) or ".", exist_ok=True)
    connection = sqlite3.connect(SQLITE_DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA journal_mode = WAL")
    return connection


@contextmanager
def connection():
    db = _connect()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    with connection() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                extra_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS ix_messages_session_id ON messages(session_id, id);
            CREATE TABLE IF NOT EXISTS documents (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
                filename TEXT NOT NULL,
                chunk_count INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE INDEX IF NOT EXISTS ix_documents_session_id ON documents(session_id);
        """)
    logger.info("SQLITE READY | database=%s", SQLITE_DB_PATH)


def load_all_sessions():
    with connection() as db:
        rows = db.execute("SELECT * FROM sessions ORDER BY updated_at DESC").fetchall()
        output = {}
        for row in rows:
            messages = db.execute(
                "SELECT role, content, extra_json FROM messages WHERE session_id=? ORDER BY id",
                (row["id"],),
            ).fetchall()
            output[row["id"]] = {
                "id": row["id"], "title": row["title"],
                "created_at": row["created_at"], "updated_at": row["updated_at"],
                "messages": [
                    {"role": m["role"], "content": m["content"], **json.loads(m["extra_json"] or "{}")}
                    for m in messages
                ],
            }
        return output


def create_session_record(session):
    with connection() as db:
        db.execute(
            "INSERT INTO sessions(id,title,created_at,updated_at) VALUES(?,?,?,?)",
            (session["id"], session["title"], session["created_at"], session["updated_at"]),
        )


def update_session_record(session):
    with connection() as db:
        db.execute(
            "UPDATE sessions SET title=?, updated_at=? WHERE id=?",
            (session["title"], session["updated_at"], session["id"]),
        )


def add_message(session_id, message):
    extra = {k: v for k, v in message.items() if k not in {"role", "content"}}
    with connection() as db:
        db.execute(
            "INSERT INTO messages(session_id,role,content,extra_json) VALUES(?,?,?,?)",
            (session_id, message["role"], message["content"], json.dumps(extra, ensure_ascii=False)),
        )


def add_document(session_id, document_id, filename, chunk_count):
    with connection() as db:
        db.execute(
            "INSERT INTO documents(id,session_id,filename,chunk_count) VALUES(?,?,?,?)",
            (document_id, session_id, filename, chunk_count),
        )


def list_documents(session_id):
    with connection() as db:
        rows = db.execute(
            "SELECT id AS document_id, filename, chunk_count FROM documents WHERE session_id=? ORDER BY created_at",
            (session_id,),
        ).fetchall()
        return [dict(row) for row in rows]


def delete_document_record(session_id, document_id):
    with connection() as db:
        cursor = db.execute("DELETE FROM documents WHERE session_id=? AND id=?", (session_id, document_id))
        return cursor.rowcount > 0


def delete_session_record(session_id):
    with connection() as db:
        db.execute("DELETE FROM sessions WHERE id=?", (session_id,))


def clear_all_records():
    with connection() as db:
        db.execute("DELETE FROM sessions")
