"""Dispatches tool calls through the registry with observability and guardrails."""
from __future__ import annotations

import logging
import time
from typing import Any

from mcp_server.registry import registry
from guardrails.validators import validate_tool_output
from observability.metrics import tool_call_counter, tool_latency_histogram
from observability.tracing import get_tracer

logger = logging.getLogger(__name__)
tracer = get_tracer(__name__)


async def dispatch_tool(tool_name: str, **kwargs: Any) -> Any:
    """
    Resolve a tool from the registry, execute it, validate output,
    record metrics, and return the result.
    """
    descriptor = registry.get_tool(tool_name)
    if descriptor is None:
        raise ValueError(f"Unknown tool: {tool_name}")

    with tracer.start_as_current_span(f"tool.{tool_name}") as span:
        span.set_attribute("tool.name", tool_name)
        span.set_attribute("tool.args", str(kwargs))

        start = time.perf_counter()
        try:
            result = await descriptor.handler(**kwargs)
            elapsed = time.perf_counter() - start

            tool_call_counter.labels(tool=tool_name, status="success").inc()
            tool_latency_histogram.labels(tool=tool_name).observe(elapsed)

            validated = validate_tool_output(tool_name, result)
            span.set_attribute("tool.status", "success")
            return validated

        except Exception as exc:
            elapsed = time.perf_counter() - start
            tool_call_counter.labels(tool=tool_name, status="error").inc()
            tool_latency_histogram.labels(tool=tool_name).observe(elapsed)
            span.set_attribute("tool.status", "error")
            span.record_exception(exc)
            logger.exception("Tool %s failed: %s", tool_name, exc)
            raise
