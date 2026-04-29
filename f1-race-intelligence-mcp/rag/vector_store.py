"""
Vector store — embedded ChromaDB (local persistent directory).

No server process required. Chroma runs in-process and persists to disk.
"""
from __future__ import annotations

import logging
import uuid
from pathlib import Path
from typing import Any

from mcp_server.config import settings
from rag.chunking import DocumentChunk
from rag.embeddings import embed_texts, embed_query

logger = logging.getLogger(__name__)

_store: "ChromaVectorStore | None" = None


class ChromaVectorStore:
    """Embedded (in-process) ChromaDB — no Docker, no server."""

    def __init__(self) -> None:
        import chromadb

        persist_dir = Path(settings.chroma_persist_dir)
        persist_dir.mkdir(parents=True, exist_ok=True)

        self._client = chromadb.PersistentClient(path=str(persist_dir))
        self._collection_name = settings.rag_collection
        logger.info("Embedded Chroma initialised at %s", persist_dir)

    def _get_collection(self):
        return self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    async def collection_exists(self) -> bool:
        try:
            cols = self._client.list_collections()
            return any(c.name == self._collection_name for c in cols)
        except Exception:
            return False

    async def upsert(self, chunks: list[DocumentChunk]) -> None:
        collection = self._get_collection()
        texts = [c.text for c in chunks]
        embeddings = embed_texts(texts)
        ids = [str(uuid.uuid4()) for _ in chunks]
        metadatas = [c.metadata for c in chunks]

        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        logger.info(
            "Upserted %d chunks into collection '%s'", len(chunks), self._collection_name
        )

    async def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        collection = self._get_collection()
        q_emb = embed_query(query)
        results = collection.query(
            query_embeddings=[q_emb],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for i, doc in enumerate(results["documents"][0]):
            hits.append(
                {
                    "text": doc,
                    "metadata": results["metadatas"][0][i],
                    "score": round(1.0 - float(results["distances"][0][i]), 4),
                }
            )
        return hits


def get_vector_store() -> ChromaVectorStore:
    global _store
    if _store is None:
        _store = ChromaVectorStore()
    return _store
