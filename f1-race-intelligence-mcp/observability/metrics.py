"""Prometheus metrics definitions and configuration."""
from __future__ import annotations

from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry

# Use default registry
tool_call_counter = Counter(
    "pitwall_tool_calls_total",
    "Total tool invocations",
    ["tool", "status"],
)

tool_latency_histogram = Histogram(
    "pitwall_tool_latency_seconds",
    "Tool execution latency",
    ["tool"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
)

agent_call_counter = Counter(
    "pitwall_agent_calls_total",
    "Total agent invocations",
    ["agent", "status"],
)

agent_latency_histogram = Histogram(
    "pitwall_agent_latency_seconds",
    "Agent execution latency",
    ["agent"],
    buckets=[0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0],
)

rag_retrieval_counter = Counter(
    "pitwall_rag_retrievals_total",
    "Total RAG retrieval calls",
    ["status"],
)

rag_retrieval_latency = Histogram(
    "pitwall_rag_retrieval_seconds",
    "RAG retrieval latency",
    buckets=[0.05, 0.1, 0.25, 0.5, 1.0, 2.5],
)

confidence_gauge = Gauge(
    "pitwall_last_response_confidence",
    "Confidence score of the last MCP response",
    ["agent"],
)

openf1_request_counter = Counter(
    "pitwall_openf1_requests_total",
    "Total OpenF1 API requests",
    ["endpoint", "status"],
)


def configure_metrics() -> None:
    """Called at startup — metrics are auto-registered via module import."""
    pass  # Metrics register themselves on import
