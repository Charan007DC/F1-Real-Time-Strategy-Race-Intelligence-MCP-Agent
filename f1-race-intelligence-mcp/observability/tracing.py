"""
OpenTelemetry tracing — local execution.

When phoenix_enabled=True in config, exports spans to a locally running
Arize Phoenix process (pip install arize-phoenix; python -m phoenix.server.main).
Otherwise falls back to a no-op tracer so the rest of the code is unaffected.
"""
from __future__ import annotations

import logging

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.resources import Resource

logger = logging.getLogger(__name__)


def configure_tracing(otlp_endpoint: str | None = None, enabled: bool = False) -> None:
    """
    Configure OpenTelemetry tracing for local execution.

    - enabled=True + otlp_endpoint: export to local Phoenix via OTLP gRPC
    - enabled=False (default): no-op — spans are created but not exported,
      so all instrumentation code works without any external process.
    """
    resource = Resource.create({"service.name": "pitwall-ai-mcp"})
    provider = TracerProvider(resource=resource)

    if enabled and otlp_endpoint:
        try:
            from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter

            exporter = OTLPSpanExporter(endpoint=otlp_endpoint, insecure=True)
            provider.add_span_processor(BatchSpanProcessor(exporter))
            logger.info("OTLP tracing → %s", otlp_endpoint)
        except Exception as exc:
            logger.warning(
                "OTLP exporter unavailable (%s). Tracing disabled — run "
                "`python -m phoenix.server.main` to enable.",
                exc,
            )
    else:
        # No-op: provider has no exporters; spans are created but discarded.
        logger.debug("Tracing running in no-op mode (PHOENIX_ENABLED=false)")

    trace.set_tracer_provider(provider)


def get_tracer(name: str) -> trace.Tracer:
    """Get a named tracer. Always safe to call."""
    return trace.get_tracer(name)
