"""Opponent Intelligence Agent — rival strategy prediction and threat scoring."""
from __future__ import annotations

import json
import logging
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from mcp_server.registry import registry, AgentDescriptor
from model_gateway import chat
from tools.openf1_client import (
    get_position, get_intervals, get_pit, get_stints,
    get_championship_drivers, get_championship_teams,
)
from agents.opponent_intel_agent.threat_model import compute_threat_score

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an F1 opponent intelligence analyst. Given competitor data,
produce a JSON response with:
- threat_summary: overall competitive picture
- top_threats: list of highest-threat drivers with reasoning
- predicted_strategies: predicted pit strategies for key rivals
- defensive_recommendations: what our driver should do
- confidence: float 0-1"""


class OpponentState(TypedDict):
    session_key: int
    driver_number: int
    year: int
    query: str
    positions: list
    intervals: list
    pit_data: list
    stints_by_driver: dict
    threat_scores: list
    championship_context: dict
    reasoning: dict
    error: str | None


async def _fetch_positions(state: OpponentState) -> OpponentState:
    try:
        state["positions"] = await get_position(state["session_key"])
    except Exception as exc:
        logger.warning("Position fetch failed: %s", exc)
        state["positions"] = []
    return state


async def _fetch_intervals(state: OpponentState) -> OpponentState:
    try:
        state["intervals"] = await get_intervals(state["session_key"])
    except Exception as exc:
        logger.warning("Intervals fetch failed: %s", exc)
        state["intervals"] = []
    return state


async def _fetch_pit_and_stints(state: OpponentState) -> OpponentState:
    try:
        state["pit_data"] = await get_pit(state["session_key"])
        driver_nums = list(
            {int(p.get("driver_number", 0)) for p in state["positions"] if p.get("driver_number")}
        )
        stints_map: dict[int, list] = {}
        for dn in driver_nums[:10]:
            try:
                stints_map[dn] = await get_stints(state["session_key"], dn)
            except Exception:
                stints_map[dn] = []
        state["stints_by_driver"] = stints_map
    except Exception as exc:
        logger.warning("Pit/stints fetch failed: %s", exc)
        state["pit_data"] = []
        state["stints_by_driver"] = {}
    return state


async def _fetch_championship(state: OpponentState) -> OpponentState:
    try:
        drivers = await get_championship_drivers(state["year"])
        teams = await get_championship_teams(state["year"])
        state["championship_context"] = {"drivers": drivers[:10], "teams": teams[:5]}
    except Exception as exc:
        logger.warning("Championship data fetch failed: %s", exc)
        state["championship_context"] = {}
    return state


async def _compute_threats(state: OpponentState) -> OpponentState:
    threats = []
    for dn, stints in state.get("stints_by_driver", {}).items():
        if dn == state["driver_number"]:
            continue
        try:
            score = compute_threat_score(
                dn,
                state.get("intervals", []),
                stints,
                [p for p in state.get("pit_data", []) if int(p.get("driver_number", -1)) == dn],
                state.get("positions", []),
            )
            threats.append(score)
        except Exception as exc:
            logger.warning("Threat score failed for driver %d: %s", dn, exc)

    threats.sort(key=lambda t: t["threat_score"], reverse=True)
    state["threat_scores"] = threats
    return state


async def _reason(state: OpponentState) -> OpponentState:
    data = {
        "top_threats": state.get("threat_scores", [])[:5],
        "championship_context": state.get("championship_context", {}),
        "pit_stops_so_far": len(state.get("pit_data", [])),
    }
    try:
        response = await chat(
            agent_role="opponent",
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
        logger.exception("Opponent reasoning failed: %s", exc)
        state["reasoning"] = {
            "threat_summary": "Unavailable",
            "confidence": 0.0,
            "error": str(exc),
        }
    return state


def _build_graph():
    g = StateGraph(OpponentState)
    g.add_node("fetch_positions", _fetch_positions)
    g.add_node("fetch_intervals", _fetch_intervals)
    g.add_node("fetch_pit_and_stints", _fetch_pit_and_stints)
    g.add_node("fetch_championship", _fetch_championship)
    g.add_node("compute_threats", _compute_threats)
    g.add_node("reason", _reason)

    g.set_entry_point("fetch_positions")
    g.add_edge("fetch_positions", "fetch_intervals")
    g.add_edge("fetch_intervals", "fetch_pit_and_stints")
    g.add_edge("fetch_pit_and_stints", "fetch_championship")
    g.add_edge("fetch_championship", "compute_threats")
    g.add_edge("compute_threats", "reason")
    g.add_edge("reason", END)
    return g.compile()


_graph = _build_graph()


async def run_opponent_agent(request: Any) -> dict[str, Any]:
    ctx = request.context
    session_key = ctx.get("session_key")
    driver_number = request.driver_number or ctx.get("driver_number")
    year = request.year or ctx.get("year", 2024)

    if not session_key or not driver_number:
        raise ValueError("opponent_intel_agent requires session_key and driver_number")

    initial: OpponentState = {
        "session_key": int(session_key),
        "driver_number": int(driver_number),
        "year": int(year),
        "query": request.query,
        "positions": [],
        "intervals": [],
        "pit_data": [],
        "stints_by_driver": {},
        "threat_scores": [],
        "championship_context": {},
        "reasoning": {},
        "error": None,
    }

    final = await _graph.ainvoke(initial)
    return {
        "agent": "opponent_intel_agent",
        "threat_scores": final.get("threat_scores", [])[:5],
        "championship_context": final.get("championship_context"),
        "reasoning": final.get("reasoning"),
        "confidence": final.get("reasoning", {}).get("confidence", 0.0),
    }


registry.register_agent(AgentDescriptor(
    name="opponent_intel_agent",
    description="Opponent intelligence: threat scoring, rival strategy prediction",
    intents=["opponent", "rival", "threat", "competitor", "championship", "gap", "position"],
    handler=run_opponent_agent,
    tools=["get_pit_stop_analysis"],
))
