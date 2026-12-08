"""Application state cache backed by SQLite persistence."""
from datetime import datetime, timezone
from uuid import uuid4

from .database import init_db, load_all_sessions, create_session_record, update_session_record

init_db()
sessions = load_all_sessions()


def create_session():
    sid = str(uuid4())
    now = datetime.now(timezone.utc).isoformat()
    session = {
        "id": sid, "title": "New chat", "created_at": now,
        "updated_at": now, "messages": [],
    }
    create_session_record(session)
    sessions[sid] = session
    return session


def touch(session):
    session["updated_at"] = datetime.now(timezone.utc).isoformat()
    update_session_record(session)
