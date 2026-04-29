"""RAG retriever — semantic search over the vector store."""
from __future__ import annotations

import logging
from typing import Any

from mcp_server.config import settings
from rag.vector_store import get_vector_store

logger = logging.getLogger(__name__)

_store = None


def _get_store():
    global _store
    if _store is None:
        _store = get_vector_store()
    return _store


async def retrieve_regulations(query: str, top_k: int | None = None) -> list[dict[str, Any]]:
    """
    Retrieve the most relevant FIA regulation passages for a query.
    Returns a list of dicts with 'text', 'metadata', and 'score'.
    """
    k = top_k or settings.rag_top_k
    store = _get_store()
    try:
        results = await store.search(query, top_k=k)
        logger.debug("Retrieved %d passages for query: %s", len(results), query[:80])
        return results
    except Exception as exc:
        logger.exception("Retrieval failed for query '%s': %s", query, exc)
        raise
