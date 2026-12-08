import os
from dotenv import load_dotenv

BACKEND_DIR = os.path.dirname(os.path.dirname(__file__))
load_dotenv(os.path.join(BACKEND_DIR, ".env"))

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "llama3.2:latest")
EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "120"))
TOP_K = int(os.getenv("TOP_K", "4"))
MAX_TOOL_ITERATIONS = int(os.getenv("MAX_TOOL_ITERATIONS", "5"))
UPLOAD_DIR = os.path.join(BACKEND_DIR, "uploads")
def _backend_path(value: str) -> str:
    """Resolve relative persistent paths against the backend folder, not the shell cwd."""
    return value if os.path.isabs(value) else os.path.abspath(os.path.join(BACKEND_DIR, value))

CHROMA_PERSIST_DIR = _backend_path(os.getenv("CHROMA_PERSIST_DIR", "chroma_db"))
CHROMA_COLLECTION_NAME = os.getenv("CHROMA_COLLECTION_NAME", "manual_rag_documents")
SQLITE_DB_PATH = _backend_path(os.getenv("SQLITE_DB_PATH", os.path.join("data", "rag_chat.db")))
RAG_MIN_SIMILARITY = float(os.getenv("RAG_MIN_SIMILARITY", "0.35"))
