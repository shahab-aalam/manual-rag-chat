"""Custom RAG pipeline: Ollama embeddings + ChromaDB. No LangChain."""
import asyncio
import logging
import os
import time
from functools import lru_cache
from uuid import uuid4

import chromadb
import httpx

from .config import (
    OLLAMA_BASE_URL, EMBED_MODEL, CHUNK_SIZE, CHUNK_OVERLAP, TOP_K,
    CHROMA_PERSIST_DIR, CHROMA_COLLECTION_NAME, RAG_MIN_SIMILARITY,
)
from .database import add_document, list_documents, delete_document_record

logger = logging.getLogger(__name__)



@lru_cache(maxsize=1)
def get_chroma_collection():
    os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)

    logger.info(
        "CHROMA INITIALIZING | directory=%s | collection=%s",
        CHROMA_PERSIST_DIR,
        CHROMA_COLLECTION_NAME
    )

    client = chromadb.HttpClient(
                                    host="localhost",
                                    port=8001
                                )

    collection = client.get_or_create_collection(
        name=CHROMA_COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    logger.info(
        "CHROMA READY | collection=%s",
        CHROMA_COLLECTION_NAME
    )

    return collection



async def create_embeddings(texts):
    """Create vectors directly through Ollama's /api/embed endpoint."""
    if not texts:
        return []
    started = time.perf_counter()
    logger.info("EMBEDDING REQUEST | provider=Ollama | model=%s | inputs=%d", EMBED_MODEL, len(texts))
    async with httpx.AsyncClient(timeout=180) as client:
        response = await client.post(
            f"{OLLAMA_BASE_URL}/api/embed",
            json={"model": EMBED_MODEL, "input": texts},
        )
        response.raise_for_status()
        vectors = response.json().get("embeddings", [])
    if len(vectors) != len(texts):
        raise RuntimeError(f"Embedding count mismatch: expected {len(texts)}, received {len(vectors)}")
    logger.info("EMBEDDING COMPLETED | model=%s | vectors=%d | dimensions=%d | duration_ms=%.1f",
                EMBED_MODEL, len(vectors), len(vectors[0]) if vectors else 0,
                (time.perf_counter() - started) * 1000)
    return vectors


def split_text(text: str):
    """Split text into overlapping chunks using plain Python."""
    normalized = " ".join(text.split())
    if not normalized:
        logger.warning("CHUNKING SKIPPED | reason=empty_text")
        return []
    chunks, start = [], 0
    while start < len(normalized):
        end = min(start + CHUNK_SIZE, len(normalized))
        if end < len(normalized):
            boundary = normalized.rfind(" ", start + int(CHUNK_SIZE * 0.65), end)
            if boundary > start:
                end = boundary
        chunk = normalized[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(normalized):
            break
        start = max(end - CHUNK_OVERLAP, start + 1)
    logger.info("TEXT SPLITTING COMPLETED | input_chars=%d | chunks=%d | chunk_size=%d | overlap=%d",
                len(normalized), len(chunks), CHUNK_SIZE, CHUNK_OVERLAP)
    return chunks


async def index_text(session_id, document_id, filename, text):
    started = time.perf_counter()
    logger.info("DOCUMENT INDEXING STARTED | session_id=%s | document_id=%s | filename=%s | chars=%d",
                session_id, document_id, filename, len(text))
    chunks = split_text(text)
    if not chunks:
        raise ValueError("The uploaded file contains no readable text.")
    vectors = await create_embeddings(chunks)
    ids = [str(uuid4()) for _ in chunks]
    metadata = [{
        "session_id": session_id, "document_id": document_id,
        "filename": filename, "chunk_index": index,
    } for index in range(len(chunks))]
    await asyncio.to_thread(
        get_chroma_collection().add,
        ids=ids, documents=chunks, embeddings=vectors, metadatas=metadata,
    )
    add_document(session_id, document_id, filename, len(chunks))
    logger.info("DOCUMENT INDEXING COMPLETED | session_id=%s | document_id=%s | chunks=%d | vector_store=Chroma | duration_ms=%.1f",
                session_id, document_id, len(chunks), (time.perf_counter() - started) * 1000)
    return len(chunks)


async def retrieve(session_id, question, top_k=TOP_K):
    started = time.perf_counter()
    session_docs = list_documents(session_id)
    if not session_docs:
        logger.info("RETRIEVAL SKIPPED | session_id=%s | reason=no_documents_in_session", session_id)
        return []
    logger.info("CHROMA RETRIEVAL STARTED | session_id=%s | query=%s | top_k=%d", session_id, question[:300], top_k)
    query_vector = (await create_embeddings([question]))[0]
    result = await asyncio.to_thread(
        get_chroma_collection().query,
        query_embeddings=[query_vector], n_results=top_k,
        where={"session_id": session_id},
        include=["documents", "metadatas", "distances"],
    )
    selected = []
    ids = (result.get("ids") or [[]])[0]
    docs = (result.get("documents") or [[]])[0]
    metadatas = (result.get("metadatas") or [[]])[0]
    distances = (result.get("distances") or [[]])[0]
    for rank, (chunk_id, content, metadata, distance) in enumerate(zip(ids, docs, metadatas, distances), 1):
        # For cosine distance, similarity = 1 - distance. Keep the value in [-1, 1].
        similarity = 1.0 - float(distance)
        accepted = similarity >= RAG_MIN_SIMILARITY
        logger.info("CHROMA RESULT #%d | filename=%s | document_id=%s | chunk_index=%s | distance=%.4f | similarity=%.4f | accepted=%s",
                    rank, metadata.get("filename"), metadata.get("document_id"),
                    metadata.get("chunk_index"), float(distance), similarity, accepted)
        if accepted:
            selected.append({
                "filename": metadata.get("filename", "Unknown file"),
                "document_id": metadata.get("document_id"),
                "chunk_index": metadata.get("chunk_index", 0),
                "content": content, "score": round(similarity, 4),
            })
    logger.info("CHROMA RETRIEVAL COMPLETED | session_id=%s | returned=%d | selected=%d | duration_ms=%.1f",
                session_id, len(ids), len(selected), (time.perf_counter() - started) * 1000)
    return selected


def delete_document_vectors(session_id, document_id):
    collection = get_chroma_collection()
    collection.delete(where={"$and": [{"session_id": session_id}, {"document_id": document_id}]})
    deleted = delete_document_record(session_id, document_id)
    logger.info("CHROMA DOCUMENT DELETED | session_id=%s | document_id=%s | metadata_deleted=%s",
                session_id, document_id, deleted)
    return deleted


def delete_session_vectors(session_id):
    collection = get_chroma_collection()
    collection.delete(where={"session_id": session_id})
    logger.info("CHROMA SESSION VECTORS DELETED | session_id=%s", session_id)
