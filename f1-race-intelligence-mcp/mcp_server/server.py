"""FastAPI MCP server — local execution entry point."""
from __future__ import annotations

import logging

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import make_asgi_app

from mcp_server.config import settings
from mcp_server.router import MCPRequest, MCPResponse, route_request
from mcp_server.registry import registry
from observability.logging_config import configure_logging
from observability.tracing import configure_tracing
from observability.metrics import configure_metrics

# Agent registrations (side-effect imports populate the registry)
import agents.telemetry_agent.agent as _tel          # noqa: F401
import agents.strategy_agent.agent as _strat         # noqa: F401
import agents.opponent_intel_agent.agent as _opp     # noqa: F401
import agents.event_prediction_agent.agent as _evt   # noqa: F401
import agents.race_engineer_agent.agent as _eng      # noqa: F401

# Tool registrations
import tools.openf1_client                           # noqa: F401
import tools.telemetry_tools                         # noqa: F401
import tools.strategy_tools                          # noqa: F401
import tools.race_control_tools                      # noqa: F401
import tools.weather_tools                           # noqa: F401
import tools.pit_tools                               # noqa: F401
import tools.regulations_tools                       # noqa: F401
import tools.vector_search_tool                      # noqa: F401

configure_logging()
configure_tracing(
    otlp_endpoint=settings.otlp_endpoint,
    enabled=settings.phoenix_enabled,
)
configure_metrics()

logger = logging.getLogger(__name__)

app = FastAPI(
    title="PitWallAI — F1 Strategy Intelligence MCP",
    version="1.0.0",
    description="Real-time multi-agent F1 race strategy platform (local execution)",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Prometheus metrics endpoint
metrics_app = make_asgi_app()
app.mount("/metrics", metrics_app)


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "agents": registry.list_agents(),
        "tools": registry.list_tools(),
    }


@app.post("/mcp/query", response_model=MCPResponse)
async def mcp_query(request: MCPRequest) -> MCPResponse:
    """Main MCP endpoint — routes query through multi-agent pipeline."""
    try:
        return await route_request(request)
    except Exception as exc:
        logger.exception("MCP query failed: %s", exc)
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/mcp/agents")
async def list_agents() -> dict:
    return {"agents": registry.list_agents()}


@app.get("/mcp/tools")
async def list_tools() -> dict:
    return {"tools": registry.list_tools()}
