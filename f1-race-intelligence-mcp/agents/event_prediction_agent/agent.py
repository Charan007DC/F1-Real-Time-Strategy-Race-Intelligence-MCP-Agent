"""Event Prediction Agent — safety car, incident risk, weather strategy."""
from __future__ import annotations

import json
import logging
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from mcp_server.registry import registry, AgentDescriptor
from model_gateway import chat
from tools.openf1_client import get_race_control, get_weather, get_intervals
from agents.event_prediction_agent.risk_model import (
    compute_safety_car_probability,
    compute_incident_risk,
    compute_weather_strategy_risk,
)

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an F1 event prediction specialist. Analyse race control,
weather, and interval data to predict upcoming events. Respond in JSON with:
- event_summary: current race situation
- sc_prediction: safety car likelihood and timing
- weather_prediction: weather impact on strategy
- recommended_actions: immediate strategic actions
- confidence: float 0-1"""


class EventState(TypedDict):
    session_key: int
    circuit: str
    current_lap: int
    total_laps: int
    query: str
    race_control: list
    weather: list
    intervals: list
    sc_risk: dict
    incident_risk: dict
    weather_risk: dict
    reasoning: dict
    error: str | None


async def _fetch_race_control(state: EventState) -> EventState:
    try:
        state["race_control"] = await get_race_control(state["session_key"])
    except Exception as exc:
        logger.warning("Race control fetch failed: %s", exc)
        state["race_control"] = []
    return state


async def _fetch_weather(state: EventState) -> EventState:
    try:
        state["weather"] = await get_weather(state["session_key"])
    except Exception as exc:
        logger.warning("Weather fetch failed: %s", exc)
        state["weather"] = []
    return state


async def _fetch_intervals(state: EventState) -> EventState:
    try:
        state["intervals"] = await get_intervals(state["session_key"])
    except Exception as exc:
        logger.warning("Intervals fetch failed: %s", exc)
        state["intervals"] = []
    return state


async def _compute_risks(state: EventState) -> EventState:
    state["sc_risk"] = compute_safety_car_probability(
        state.get("race_control", []),
        state.get("weather", []),
        circuit=state.get("circuit", "default"),
        current_lap=state.get("current_lap", 1),
        total_laps=state.get("total_laps", 57),
    )
    state["incident_risk"] = compute_incident_risk(
        state.get("race_control", []),
        state.get("intervals", []),
        state.get("current_lap", 1),
    )
    state["weather_risk"] = compute_weather_strategy_risk(state.get("weather", []))
    return state


async def _reason(state: EventState) -> EventState:
    data = {
        "sc_risk": state.get("sc_risk"),
        "incident_risk": state.get("incident_risk"),
        "weather_risk": state.get("weather_risk"),
        "recent_race_control": state.get("race_control", [])[-5:],
    }
    try:
        response = await chat(
            agent_role="event",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": (
                        f"Query: {state['query']}\n\n"
                        f"Data:\n{json.dumps(data, indent=2, default=str)}"
                    ),
                },
            ],
            temperature=0.1,
        )
        state["reasoning"] = response.parsed
        state["reasoning"]["model"] = response.model_id
        state["reasoning"]["provider"] = response.provider
    except Exception as exc:
        logger.exception("Event reasoning failed: %s", exc)
        state["reasoning"] = {
            "event_summary": "Unavailable",
            "confidence": 0.0,
            "error": str(exc),
        }
    return state


def _build_graph():
    g = StateGraph(EventState)
    g.add_node("fetch_race_control", _fetch_race_control)
    g.add_node("fetch_weather", _fetch_weather)
    g.add_node("fetch_intervals", _fetch_intervals)
    g.add_node("compute_risks", _compute_risks)
    g.add_node("reason", _reason)

    g.set_entry_point("fetch_race_control")
    g.add_edge("fetch_race_control", "fetch_weather")
    g.add_edge("fetch_weather", "fetch_intervals")
    g.add_edge("fetch_intervals", "compute_risks")
    g.add_edge("compute_risks", "reason")
    g.add_edge("reason", END)
    return g.compile()


_graph = _build_graph()


async def run_event_prediction_agent(request: Any) -> dict[str, Any]:
    ctx = request.context
    session_key = ctx.get("session_key")
    if not session_key:
        raise ValueError("event_prediction_agent requires session_key")

    initial: EventState = {
        "session_key": int(session_key),
        "circuit": ctx.get("circuit", "default"),
        "current_lap": int(ctx.get("current_lap", 1)),
        "total_laps": int(ctx.get("total_laps", 57)),
        "query": request.query,
        "race_control": [],
        "weather": [],
        "intervals": [],
        "sc_risk": {},
        "incident_risk": {},
        "weather_risk": {},
        "reasoning": {},
        "error": None,
    }

    final = await _graph.ainvoke(initial)
    return {
        "agent": "event_prediction_agent",
        "sc_risk": final.get("sc_risk"),
        "incident_risk": final.get("incident_risk"),
        "weather_risk": final.get("weather_risk"),
        "reasoning": final.get("reasoning"),
        "confidence": final.get("reasoning", {}).get("confidence", 0.0),
    }


registry.register_agent(AgentDescriptor(
    name="event_prediction_agent",
    description="Event prediction: safety car, incidents, weather strategy",
    intents=["safety car", "incident", "weather", "rain", "risk", "flag", "vsc", "event"],
    handler=run_event_prediction_agent,
    tools=["get_safety_car_periods", "get_incidents", "get_weather_summary"],
))
