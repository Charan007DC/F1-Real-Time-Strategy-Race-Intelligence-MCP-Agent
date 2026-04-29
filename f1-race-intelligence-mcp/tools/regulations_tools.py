"""Regulations retrieval tool — wraps RAG retriever for FIA documents."""
from __future__ import annotations

import logging
from typing import Any

from rag.retriever import retrieve_regulations
from mcp_server.registry import registry, ToolDescriptor

logger = logging.getLogger(__name__)


async def query_regulations(query: str, top_k: int = 5) -> dict[str, Any]:
    """
    Retrieve relevant FIA regulation passages for a given query.
    Returns ranked chunks with source metadata.
    """
    results = await retrieve_regulations(query, top_k=top_k)
    return {
        "query": query,
        "top_k": top_k,
        "results": results,
    }


async def validate_strategy_legality(strategy_description: str) -> dict[str, Any]:
    """
    Check a proposed strategy against FIA regulations via RAG.
    Returns relevant regulation passages and a legality assessment.
    """
    # Retrieve relevant regulation passages
    passages = await retrieve_regulations(strategy_description, top_k=5)

    # Check for known constraint keywords
    constraint_keywords = [
        "mandatory pit stop", "minimum two compounds", "parc fermé",
        "unsafe release", "pit lane speed limit", "tire allocation",
    ]
    flagged = []
    for kw in constraint_keywords:
        if any(kw.lower() in p.get("text", "").lower() for p in passages):
            flagged.append(kw)

    return {
        "strategy": strategy_description,
        "regulation_passages": passages,
        "flagged_constraints": flagged,
        "requires_review": len(flagged) > 0,
    }


# Register tools
registry.register_tool(ToolDescriptor(
    name="query_regulations",
    description="Retrieve FIA regulation passages relevant to a query",
    handler=query_regulations,
))
registry.register_tool(ToolDescriptor(
    name="validate_strategy_legality",
    description="Check a strategy description against FIA regulations",
    handler=validate_strategy_legality,
))
