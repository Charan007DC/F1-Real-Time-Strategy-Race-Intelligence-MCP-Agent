"""Vector search tool — exposes semantic search over the RAG vector store."""
from __future__ import annotations

import logging
from typing import Any

from rag.retriever import retrieve_regulations
from mcp_server.registry import registry, ToolDescriptor

logger = logging.getLogger(__name__)


async def vector_search(query: str, collection: str = "f1_regulations", top_k: int = 5) -> dict[str, Any]:
    """
    Perform semantic vector search over a named collection.
    Currently routes to the regulations collection; extend for additional collections.
    """
    if collection == "f1_regulations":
        results = await retrieve_regulations(query, top_k=top_k)
    else:
        raise ValueError(f"Unknown collection: {collection}")

    return {
        "query": query,
        "collection": collection,
        "top_k": top_k,
        "hits": results,
    }


# Register tool
registry.register_tool(ToolDescriptor(
    name="vector_search",
    description="Semantic vector search over F1 knowledge collections",
    handler=vector_search,
))
