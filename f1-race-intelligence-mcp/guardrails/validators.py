"""Central validation entry points for tool and agent outputs."""
from __future__ import annotations

import logging
from typing import Any

from guardrails.hallucination_guard import guard_llm_output
from guardrails.schema_checks import SCHEMA_MAP
from guardrails.policy_constraints import validate_strategy_policy

logger = logging.getLogger(__name__)


def validate_tool_output(tool_name: str, output: Any) -> Any:
    """
    Validate tool output against its schema if one exists.
    Returns validated (and possibly coerced) output.
    """
    schema_cls = SCHEMA_MAP.get(tool_name)
    if schema_cls is None:
        return output

    if not isinstance(output, dict):
        logger.warning("Tool %s returned non-dict output: %s", tool_name, type(output))
        return output

    try:
        validated = schema_cls(**output)
        return validated.model_dump()
    except Exception as exc:
        logger.warning("Schema validation failed for tool %s: %s", tool_name, exc)
        # Return original with validation error noted
        output["_schema_error"] = str(exc)
        return output


def validate_agent_response(agent_name: str, response: dict[str, Any]) -> dict[str, Any]:
    """
    Run hallucination guard and policy checks on agent response.
    """
    if not isinstance(response, dict):
        logger.warning("Agent %s returned non-dict response", agent_name)
        return {"agent": agent_name, "error": "Invalid response type", "confidence": 0.0}

    # Hallucination guard on reasoning sub-dict
    reasoning = response.get("reasoning", {})
    if isinstance(reasoning, dict):
        response["reasoning"] = guard_llm_output(reasoning, context=agent_name)

    # Policy check on strategy outputs
    if agent_name == "strategy_agent":
        mc_results = response.get("monte_carlo_top_strategies", [])
        for strat in mc_results:
            validate_strategy_policy(strat)

    return response
