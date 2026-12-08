import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
    datefmt='%H:%M:%S', force=True,
)

import os
from uuid import uuid4
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import UPLOAD_DIR, SQLITE_DB_PATH, CHROMA_PERSIST_DIR
from .state import sessions, create_session, touch
from .database import (
    list_documents as db_list_documents,
    delete_session_record, clear_all_records,
)
from .rag import index_text, delete_document_vectors, delete_session_vectors
from .chat import send_message

logger = logging.getLogger(__name__)
app = FastAPI(title="RAG Chat API - Qwen + ChromaDB + SQLite", version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:4200"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)
os.makedirs(UPLOAD_DIR, exist_ok=True)
logger.info("PERSISTENCE PATHS | sqlite=%s | chroma=%s", SQLITE_DB_PATH, CHROMA_PERSIST_DIR)


class ChatRequest(BaseModel):
    session_id: str
    message: str


@app.get("/")
def health():
    return {"status": "ok", "service": "rag-chat-api", "chat_model": "Qwen via Ollama"}


@app.get("/api/sessions")
def list_sessions():
    return sorted(
        [{"id": s["id"], "title": s["title"], "updated_at": s["updated_at"]}
         for s in sessions.values()],
        key=lambda item: item["updated_at"], reverse=True,
    )


@app.post("/api/sessions")
def new_session():
    return create_session()


@app.get("/api/sessions/{session_id}")
def get_session(session_id: str):
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    return sessions[session_id]


@app.delete("/api/sessions/{session_id}")
def delete_session(session_id: str):
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    delete_session_vectors(session_id)
    for filename in os.listdir(UPLOAD_DIR):
        if filename.startswith(session_id + "_"):
            try:
                os.remove(os.path.join(UPLOAD_DIR, filename))
            except OSError:
                logger.exception("UPLOAD DELETE FAILED | filename=%s", filename)
    delete_session_record(session_id)
    sessions.pop(session_id, None)
    return {"deleted": True}


@app.delete("/api/sessions")
def clear_sessions():
    session_ids = list(sessions.keys())
    for session_id in session_ids:
        delete_session_vectors(session_id)
    clear_all_records()
    sessions.clear()
    for filename in os.listdir(UPLOAD_DIR):
        path = os.path.join(UPLOAD_DIR, filename)
        if os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                logger.exception("UPLOAD DELETE FAILED | filename=%s", filename)
    return {"cleared": True}


@app.post("/api/sessions/{session_id}/documents")
async def upload_documents(session_id: str, files: list[UploadFile] = File(...)):
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    output = []
    for file in files:
        if not file.filename or not file.filename.lower().endswith(".txt"):
            raise HTTPException(400, f"Only .txt files are supported: {file.filename}")
        raw = await file.read()
        if len(raw) > 5 * 1024 * 1024:
            raise HTTPException(413, f"{file.filename} exceeds the 5 MB limit")
        try:
            content = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise HTTPException(400, f"{file.filename} must be UTF-8 encoded")
        doc_id = str(uuid4())
        safe_name = os.path.basename(file.filename).replace(" ", "_")
        disk_name = f"{session_id}_{doc_id}_{safe_name}"
        disk_path = os.path.join(UPLOAD_DIR, disk_name)
        with open(disk_path, "wb") as handle:
            handle.write(raw)
        try:
            count = await index_text(session_id, doc_id, file.filename, content)
        except Exception as exc:
            try:
                os.remove(disk_path)
            except OSError:
                pass
            logger.exception("DOCUMENT INDEXING FAILED | filename=%s", file.filename)
            raise HTTPException(502, f"Could not index {file.filename}: {exc}")
        output.append({"document_id": doc_id, "filename": file.filename, "chunks": count})
    touch(sessions[session_id])
    return {"uploaded": output}


@app.get("/api/sessions/{session_id}/documents")
def list_documents(session_id: str):
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    return db_list_documents(session_id)


@app.delete("/api/sessions/{session_id}/documents/{document_id}")
def delete_document(session_id: str, document_id: str):
    if session_id not in sessions:
        raise HTTPException(404, "Session not found")
    deleted = delete_document_vectors(session_id, document_id)
    for filename in os.listdir(UPLOAD_DIR):
        if filename.startswith(f"{session_id}_{document_id}_"):
            try:
                os.remove(os.path.join(UPLOAD_DIR, filename))
            except OSError:
                logger.exception("UPLOAD DELETE FAILED | filename=%s", filename)
    return {"deleted": bool(deleted)}


@app.post("/api/chat")
async def chat(request: ChatRequest):
    try:
        return await send_message(request.session_id, request.message)
    except KeyError as exc:
        raise HTTPException(404, str(exc))
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        logger.exception("CHAT REQUEST FAILED")
        raise HTTPException(502, f"Chat request failed: {exc}")
