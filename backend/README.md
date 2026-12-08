# Backend setup — Qwen3 4B + ChromaDB + SQLite (no LangChain)

## Architecture

- **Qwen3 4B** runs locally through Ollama and generates chat responses.
- **nomic-embed-text** runs locally through Ollama and creates document/query embeddings.
- **ChromaDB** persistently stores chunk text, embeddings, and session/document metadata.
- **SQLite** persistently stores chat sessions, message history, and uploaded document metadata.
- RAG chunking, embedding calls, vector insertion, similarity search, and tool routing are implemented directly in Python. **LangChain is not used.**
- Existing calculator and REST Countries API v5 tools remain separate under `app/tools/`.

## Requirements

- Windows 10/11 (instructions below), Python 3.12 recommended.
- Ollama installed and running. Use a recent Ollama release with the `/api/embed` endpoint and Qwen3 support.
- Internet is needed for the initial model downloads. Chat and embedding inference then run locally.

## Windows PowerShell setup

Run these commands from the `backend` directory.

### 1. Create and activate Python environment

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Download Qwen3 4B and the embedding model

```powershell
ollama pull llama3.2:latest
ollama pull nomic-embed-text
```

### 3. Test Qwen before starting the application

```powershell
ollama run llama3.2:latest
```

Ask it a question, then exit the model prompt with `/bye`.

Check installed models:

```powershell
ollama list
```

### 4. Configure the backend

Copy `.env.example` to `.env` if you want to customize settings. The application automatically loads `backend/.env`.

Default model settings:

```env
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_CHAT_MODEL=llama3.2:latest
OLLAMA_EMBED_MODEL=nomic-embed-text
```

### 5. Start FastAPI

```powershell
uvicorn app.main:app --reload --port 8000
```

API documentation: http://localhost:8000/docs

Start the Angular frontend separately using its existing instructions.

## Remove Llama 3.2 (optional)

Do not remove Llama until Qwen has successfully answered questions in the application. First verify that Qwen is installed and configured:

```powershell
ollama list
ollama run llama3.2:latest
```

After confirming Qwen works, remove the old model:

```powershell
ollama rm llama3.2
```

If your installed Llama tag is different, copy its exact name from `ollama list` and use that exact name with `ollama rm`. Removing a model only frees its local disk space; it does not change the application because `.env` now points to `llama3.2:latest`.

## Where data is stored

```text
backend/
├── data/
│   └── rag_chat.db       # SQLite: sessions, messages, document records
├── chroma_db/            # ChromaDB: vectors, chunks, metadata
└── uploads/               # Original uploaded TXT files
```

- SQLite and ChromaDB persist across backend restarts.
- Deleting a chat removes its SQLite records, Chroma vectors, and uploaded files.
- Deleting a document removes its SQLite metadata, Chroma vectors, and uploaded file.
- Do not manually delete `data/rag_chat.db` or `chroma_db/` if you want to preserve application data.
- TXT upload is supported; the current upload limit is 5 MB per file.

## RAG flow

1. The user uploads a TXT file.
2. Python splits it into overlapping chunks.
3. The backend sends chunks to Ollama's `/api/embed` endpoint using `nomic-embed-text`.
4. ChromaDB stores the vectors and chunk metadata, including `session_id` and `document_id`.
5. When a question arrives, the backend embeds the question using the same embedding model.
6. ChromaDB searches only vectors matching the current `session_id`.
7. Relevant chunks are added to the prompt sent to Qwen3 4B through Ollama's `/api/chat` endpoint.
8. The response, sources, and tool activity are saved in SQLite.

## Similarity threshold

`RAG_MIN_SIMILARITY=0.35` is the initial cosine-similarity threshold. ChromaDB returns cosine distance for this collection; the application calculates similarity as `1 - distance`. Tune the threshold using your own documents and questions.

## Logs

The terminal logs include document chunking, embedding calls, vector indexing, Chroma retrieval distances/similarity, selected sources, tool routing and execution, Qwen request duration, and total chat request duration.

## Important

- No LangChain packages or imports are used.
- Ollama remains the local model runtime; Qwen3 4B is the chat model.
- Keep `nomic-embed-text` installed even if you remove Llama. It is a separate embedding model required by RAG.
- The calculator and country tool implementations are kept in `app/tools/` and are not replaced by the model migration.
- For this local POC, run one FastAPI worker against the local Chroma persistence directory.

## Session restore and deletion behavior

- On Angular startup, the frontend first requests `GET /api/sessions`.
- If sessions exist, it opens the most recently updated session. It does not create a new chat on every browser refresh.
- If no sessions exist, it creates one new empty session.
- Deleting a session removes it from the sidebar after the backend confirms deletion. If the active session is deleted, the frontend opens another remaining session or creates a new one.
- SQLite and ChromaDB relative paths are resolved against the `backend` directory, so starting Uvicorn from a different working directory will not silently create a second database.
- Check the backend startup log line `PERSISTENCE PATHS` to confirm the exact SQLite and ChromaDB directories being used.

If sessions from an older run are not visible, check that the SQLite path printed at startup points to the database file containing those sessions. Do not delete `backend/data/rag_chat.db` when troubleshooting.
