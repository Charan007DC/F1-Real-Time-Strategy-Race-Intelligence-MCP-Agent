"""LLM reasoning layer for the Telemetry Intelligence Agent — DeepSeek-R1 via model gateway."""
from __future__ import annotations

import json
import logging
from typing import Any

from model_gateway import chat

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a Formula 1 telemetry analyst with deep expertise in:
- Lap time analysis and pace trends
- Tire degradation modelling
- ERS and DRS deployment strategy
- Sector performance optimisation

You receive structured telemetry data from OpenF1 and must provide precise,
data-grounded analysis. Never fabricate numbers. Always reference the data provided.
Respond in structured JSON with keys: summary, key_findings, recommendations, confidence."""


async def reason_on_telemetry(telemetry_data: dict[str, Any], query: str) -> dict[str, Any]:
    """
    Send telemetry data to DeepSeek-R1 (via Groq → Together AI failover) for reasoning.
    Returns structured analysis dict.
    """
    user_message = (
        f"Query: {query}\n\n"
        f"Telemetry Data:\n{json.dumps(telemetry_data, indent=2, default=str)}\n\n"
        "Provide a structured analysis based solely on the data above."
    )

    response = await chat(
        agent_role="telemetry",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_message},
        ],
        temperature=0.1,
    )

    result = response.parsed
    result["model"] = response.model_id
    result["provider"] = response.provider
    result["latency_s"] = response.latency_s
    return result
