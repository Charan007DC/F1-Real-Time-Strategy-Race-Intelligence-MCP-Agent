"""Confidence threshold enforcement for agent outputs."""
from __future__ import annotations

import logging
from typing import Any

from mcp_server.config import settings

logger = logging.getLogger(__name__)


class LowConfidenceError(Exception):
    """Raised when agent output confidence is below threshold."""
    def __init__(self, agent: str, confidence: float, threshold: float):
        self.agent = agent
        self.confidence = confidence
        self.threshold = threshold
        super().__init__(
            f"Agent '{agent}' confidence {confidence:.3f} below threshold {threshold:.3f}"
        )


def check_confidence(response: dict[str, Any]) -> float:
    """
    Extract confidence from a response dict.
    Logs a warning if below threshold but does NOT raise — allows partial results.
    Returns the confidence value.
    """
    confidence = float(response.get("confidence", 0.0))
    agent = response.get("agent", "unknown")

    if confidence < settings.confidence_threshold:
        logger.warning(
            "Low confidence response from agent '%s': %.3f (threshold: %.3f)",
            agent,
            confidence,
            settings.confidence_threshold,
        )
        response["low_confidence_warning"] = (
            f"Confidence {confidence:.3f} below threshold {settings.confidence_threshold:.3f}. "
            "Treat output with caution."
        )

    return confidence


def enforce_confidence(response: dict[str, Any], agent_name: str) -> dict[str, Any]:
    """
    Strict enforcement: raises LowConfidenceError if below threshold.
    Use for safety-critical outputs only.
    """
    confidence = float(response.get("confidence", 0.0))
    if confidence < settings.confidence_threshold:
        raise LowConfidenceError(agent_name, confidence, settings.confidence_threshold)
    return response
