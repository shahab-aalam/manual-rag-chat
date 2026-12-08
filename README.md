# Manual RAG Chat POC

A two-part Angular + FastAPI application. Vector storage and chat sessions are held in Python....
memory; NumPy is used only for vector math. No ChromaDB or SQLite.

## Prerequisites
- Python 3.10+
- Node.js 18+
- Ollama installed and running
- Angular CLI is installed through the local package scripts

## 1. Start Ollama
```bash
ollama pull llama3.2
ollama pull nomic-embed-text
ollama serve
```
If Ollama is already running as a service, do not start a second instance.

## 2. Start backend
```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1...
# Windows cmd: .venv\Scripts\activate.bat
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
API documentation: http://localhost:8000/docs

## 3. Start frontend (new terminal)
```bash
cd frontend
npm install
npm start
```
Open http://localhost:4200

## Features
- Create, select, delete and clear chat sessions
- Auto-title from the first user message
- Upload multiple TXT files (5 MB per file)
- Chunking with overlap, Ollama embeddings, NumPy cosine similarity and top-k retrieval....
- Source snippets in assistant responses
- Calculator and country lookup tools
- Local Ollama models; no cloud LLM API required

## Important POC limitations
- Sessions, message history, document chunks and embeddings are in memory and disappear
  when the FastAPI process restarts. Original uploaded files are kept in `backend/uploads`.
- One backend process only. Do not use multiple workers with this in-memory store.
- No authentication or per-user authorization. Do not expose this POC publicly.
- TXT only today. PDF support can be added by adding a PDF text extractor to the ingestion
  path while keeping the same chunk/index/retrieval interfaces.
- Tool calling depends on the selected Ollama model supporting tool calls. If your local
  model tag does not support them, use a compatible model or disable tool calling.
- The assistant can only answer from indexed files when retrieval returns relevant chunks;....
  similarity scores are ranking signals, not proof of factual correctness.

## API overview
- `POST /api/sessions` create a chat
- `GET /api/sessions` list chats
- `GET /api/sessions/{id}` load chat
- `DELETE /api/sessions/{id}` delete one chat and its files/vectors
- `DELETE /api/sessions` clear all
- `POST /api/sessions/{id}/documents` upload and index TXT files
- `GET /api/sessions/{id}/documents` list indexed files
- `DELETE /api/sessions/{id}/documents/{document_id}` remove a document
- `POST /api/chat` send a message

## Configuration
Environment variables are documented in `backend/.env.example`. They can be set in your
shell before starting Uvicorn. Defaults are localhost Ollama, `llama3.2`, and `nomic-embed-text`.......

test line added

added some more text on the dev branch

and more text
and more more text

application id: 6115289
installation id: 190438325

