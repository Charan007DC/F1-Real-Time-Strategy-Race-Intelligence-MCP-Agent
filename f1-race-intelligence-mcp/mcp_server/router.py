"""MCP request router — maps incoming queries to agents via intent resolution."""
from __future__ import annotations

import logging
from typing import Any

from pydantic import BaseModel, Field

from mcp_server.registry import registry, AgentDescriptor
from guardrails.validators import validate_agent_response
from guardrails.confidence_thresholds import check_confidence
from observability.tracing import get_tracer
from observability.metrics import agent_call_counter, agent_latency_histogram
import time

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)


class MCPRequest(BaseModel):
    query: str
    session_id: str = Field(default="default")
    context: dict[str, Any] = Field(default_factory=dict)
    # Optional overrides
    year: int | None = None
    round_number: int | None = None
    driver_number: int | None = None


class MCPResponse(BaseModel):
    session_id: str
    query: str
    agents_invoked: list[str]
    results: dict[str, Any]
    confidence: float
    warnings: list[str] = Field(default_factory=list)


async def route_request(request: MCPRequest) -> MCPResponse:
    """
    1. Resolve agents from intent
    2. Invoke each agent
    3. Validate + confidence-check each response
    4. Aggregate and return
    """
    with tracer.start_as_current_span("mcp.route_request") as span:
        span.set_attribute("query", request.query)
        span.set_attribute("session_id", request.session_id)

        agents: list[AgentDescriptor] = registry.resolve_agents_for_intent(
            request.query
        )
        logger.info(
            "Routing query to agents: %s",
            [a.name for a in agents],
        )

        results: dict[str, Any] = {}
        warnings: list[str] = []
        confidences: list[float] = []
        agents_invoked: list[str] = []

        for agent in agents:
            start = time.perf_counter()
            try:
                with tracer.start_as_current_span(f"agent.{agent.name}"):
                    raw = await agent.handler(request)
                elapsed = time.perf_counter() - start

                agent_call_counter.labels(agent=agent.name, status="success").inc()
                agent_latency_histogram.labels(agent=agent.name).observe(elapsed)

                validated = validate_agent_response(agent.name, raw)
                conf = check_confidence(validated)
                confidences.append(conf)

                results[agent.name] = validated
                agents_invoked.append(agent.name)

            except Exception as exc:
                elapsed = time.perf_counter() - start
                agent_call_counter.labels(agent=agent.name, status="error").inc()
                agent_latency_histogram.labels(agent=agent.name).observe(elapsed)
                logger.exception("Agent %s failed: %s", agent.name, exc)
                warnings.append(f"{agent.name}: {str(exc)}")

        overall_confidence = (
            sum(confidences) / len(confidences) if confidences else 0.0
        )

        return MCPResponse(
            session_id=request.session_id,
            query=request.query,
            agents_invoked=agents_invoked,
            results=results,
            confidence=overall_confidence,
            warnings=warnings,
        )
