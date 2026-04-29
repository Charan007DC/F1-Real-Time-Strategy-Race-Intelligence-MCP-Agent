"""Telemetry Intelligence Agent — LangGraph-based multi-step telemetry analysis."""
from __future__ import annotations

import logging
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from mcp_server.registry import registry, AgentDescriptor
from tools.telemetry_tools import (
    analyze_pace,
    analyze_tire_degradation,
    analyze_ers_usage,
    sector_performance,
)
from agents.telemetry_agent.reasoning import reason_on_telemetry

logger = logging.getLogger(__name__)


class TelemetryState(TypedDict):
    session_key: int
    driver_number: int
    query: str
    pace_data: dict
    tire_data: dict
    ers_data: dict
    sector_data: dict
    reasoning: dict
    error: str | None


async def _fetch_pace(state: TelemetryState) -> TelemetryState:
    try:
        state["pace_data"] = await analyze_pace(state["session_key"], state["driver_number"])
    except Exception as exc:
        logger.warning("Pace analysis failed: %s", exc)
        state["pace_data"] = {}
    return state


async def _fetch_tire(state: TelemetryState) -> TelemetryState:
    try:
        state["tire_data"] = await analyze_tire_degradation(state["session_key"], state["driver_number"])
    except Exception as exc:
        logger.warning("Tire degradation analysis failed: %s", exc)
        state["tire_data"] = {}
    return state


async def _fetch_ers(state: TelemetryState) -> TelemetryState:
    try:
        state["ers_data"] = await analyze_ers_usage(state["session_key"], state["driver_number"])
    except Exception as exc:
        logger.warning("ERS analysis failed: %s", exc)
        state["ers_data"] = {}
    return state


async def _fetch_sectors(state: TelemetryState) -> TelemetryState:
    try:
        state["sector_data"] = await sector_performance(state["session_key"], state["driver_number"])
    except Exception as exc:
        logger.warning("Sector analysis failed: %s", exc)
        state["sector_data"] = {}
    return state


async def _reason(state: TelemetryState) -> TelemetryState:
    combined = {
        "pace": state.get("pace_data", {}),
        "tire_degradation": state.get("tire_data", {}),
        "ers_usage": state.get("ers_data", {}),
        "sector_performance": state.get("sector_data", {}),
    }
    try:
        state["reasoning"] = await reason_on_telemetry(combined, state["query"])
    except Exception as exc:
        logger.exception("Reasoning step failed: %s", exc)
        state["reasoning"] = {
            "summary": "Reasoning unavailable",
            "key_findings": [],
            "recommendations": [],
            "confidence": 0.0,
            "error": str(exc),
        }
    return state


def _build_graph() -> Any:
    graph = StateGraph(TelemetryState)
    graph.add_node("fetch_pace", _fetch_pace)
    graph.add_node("fetch_tire", _fetch_tire)
    graph.add_node("fetch_ers", _fetch_ers)
    graph.add_node("fetch_sectors", _fetch_sectors)
    graph.add_node("reason", _reason)

    graph.set_entry_point("fetch_pace")
    graph.add_edge("fetch_pace", "fetch_tire")
    graph.add_edge("fetch_tire", "fetch_ers")
    graph.add_edge("fetch_ers", "fetch_sectors")
    graph.add_edge("fetch_sectors", "reason")
    graph.add_edge("reason", END)

    return graph.compile()


_graph = _build_graph()


async def run_telemetry_agent(request: Any) -> dict[str, Any]:
    """Entry point called by the MCP router."""
    session_key = request.context.get("session_key")
    driver_number = request.driver_number or request.context.get("driver_number")

    if not session_key or not driver_number:
        raise ValueError("telemetry_agent requires session_key and driver_number in context")

    initial_state: TelemetryState = {
        "session_key": int(session_key),
        "driver_number": int(driver_number),
        "query": request.query,
        "pace_data": {},
        "tire_data": {},
        "ers_data": {},
        "sector_data": {},
        "reasoning": {},
        "error": None,
    }

    final_state = await _graph.ainvoke(initial_state)
    return {
        "agent": "telemetry_agent",
        "session_key": session_key,
        "driver_number": driver_number,
        "pace_analysis": final_state.get("pace_data"),
        "tire_degradation": final_state.get("tire_data"),
        "ers_usage": final_state.get("ers_data"),
        "sector_performance": final_state.get("sector_data"),
        "reasoning": final_state.get("reasoning"),
        "confidence": final_state.get("reasoning", {}).get("confidence", 0.0),
    }


# Register agent
registry.register_agent(AgentDescriptor(
    name="telemetry_agent",
    description="Telemetry intelligence: pace, tire deg, ERS, sectors",
    intents=["telemetry", "pace", "tire", "ers", "sector", "lap time", "degradation"],
    handler=run_telemetry_agent,
    tools=["analyze_pace", "analyze_tire_degradation", "analyze_ers_usage", "sector_performance"],
))
