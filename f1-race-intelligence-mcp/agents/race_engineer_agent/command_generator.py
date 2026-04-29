"""Generates explainable race engineer commands grounded in data and regulations."""
from __future__ import annotations

import json
import logging
from typing import Any

from model_gateway import chat

logger = logging.getLogger(__name__)

COMMAND_SYSTEM_PROMPT = """You are a Formula 1 race engineer generating radio commands.
Commands must be:
1. Grounded in the telemetry and strategy data provided
2. Compliant with FIA regulations (check the regulation passages)
3. Clear, concise, and actionable
4. Explainable with data references

Respond in JSON with:
- command: the radio message to the driver
- rationale: data-backed explanation
- regulation_basis: relevant FIA regulation if applicable
- urgency: low|medium|high|critical
- confidence: float 0-1"""


async def generate_race_command(
    situation: dict[str, Any],
    regulation_passages: list[dict[str, Any]],
    query: str,
) -> dict[str, Any]:
    """
    Generate a race engineer command via Gemma 2 (Groq → Together AI failover).
    Grounded in live race situation data and FIA regulation passages from RAG.
    """
    reg_text = "\n".join(
        f"[{p.get('metadata', {}).get('source', 'FIA')}] {p.get('text', '')}"
        for p in regulation_passages[:3]
    )

    user_message = (
        f"Query / Situation: {query}\n\n"
        f"Current Race Data:\n{json.dumps(situation, indent=2, default=str)}\n\n"
        f"Relevant FIA Regulations:\n{reg_text}\n\n"
        "Generate the appropriate race engineer command."
    )

    response = await chat(
        agent_role="engineer",
        messages=[
            {"role": "system", "content": COMMAND_SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.05,
    )

    result = response.parsed
    result["model"] = response.model_id
    result["provider"] = response.provider
    result["latency_s"] = response.latency_s
    return result
