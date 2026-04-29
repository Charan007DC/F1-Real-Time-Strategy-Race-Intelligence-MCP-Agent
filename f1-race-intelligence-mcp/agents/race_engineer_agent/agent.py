"""Race Engineer Agent — RAG + regulations + explainable commands."""
from __future__ import annotations

import logging
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from mcp_server.registry import registry, AgentDescriptor
from tools.regulations_tools import query_regulations, validate_strategy_legality
from tools.openf1_client import get_stints, get_laps, get_intervals, get_position
from agents.race_engineer_agent.command_generator import generate_race_command

logger = logging.getLogger(__name__)


class EngineerState(TypedDict):
    session_key: int
    driver_number: int
    query: str
    regulation_passages: list
    legality_check: dict
    race_situation: dict
    command: dict
    error: str | None


async def _retrieve_regulations(state: EngineerState) -> EngineerState:
    try:
        result = await query_regulations(state["query"], top_k=5)
        state["regulation_passages"] = result.get("results", [])
    except Exception as exc:
        logger.warning("Regulation retrieval failed: %s", exc)
        state["regulation_passages"] = []
    return state


async def _validate_legality(state: EngineerState) -> EngineerState:
    try:
        state["legality_check"] = await validate_strategy_legality(state["query"])
    except Exception as exc:
        logger.warning("Legality validation failed: %s", exc)
        state["legality_check"] = {}
    return state


async def _build_race_situation(state: EngineerState) -> EngineerState:
    """Aggregate current race situation from live data."""
    try:
        stints = await get_stints(state["session_key"], state["driver_number"])
        laps = await get_laps(state["session_key"], state["driver_number"])
        intervals = await get_intervals(state["session_key"])
        positions = await get_position(state["session_key"])

        # Current lap
        current_lap = max((int(l.get("lap_number", 0)) for l in laps), default=0)

        # Current position
        driver_positions = [
            p for p in positions if int(p.get("driver_number", -1)) == state["driver_number"]
        ]
        current_position = driver_positions[-1].get("position") if driver_positions else None

        # Gap to leader
        driver_intervals = [
            i for i in intervals if int(i.get("driver_number", -1)) == state["driver_number"]
        ]
        gap_to_leader = driver_intervals[-1].get("gap_to_leader") if driver_intervals else None

        # Current stint info
        current_stint = None
        if stints:
            current_stint = max(stints, key=lambda s: int(s.get("stint_number", 0)))

        state["race_situation"] = {
            "current_lap": current_lap,
            "current_position": current_position,
            "gap_to_leader": gap_to_leader,
            "current_compound": current_stint.get("compound") if current_stint else None,
            "tire_age_laps": (
                current_lap - int(current_stint.get("lap_start", current_lap))
                if current_stint else 0
            ),
            "stint_number": current_stint.get("stint_number") if current_stint else None,
            "legality_flags": state.get("legality_check", {}).get("flagged_constraints", []),
        }
    except Exception as exc:
        logger.exception("Race situation build failed: %s", exc)
        state["race_situation"] = {}
    return state


async def _generate_command(state: EngineerState) -> EngineerState:
    try:
        state["command"] = await generate_race_command(
            situation=state.get("race_situation", {}),
            regulation_passages=state.get("regulation_passages", []),
            query=state["query"],
        )
    except Exception as exc:
        logger.exception("Command generation failed: %s", exc)
        state["command"] = {
            "command": "Unable to generate command",
            "rationale": str(exc),
            "urgency": "low",
            "confidence": 0.0,
        }
    return state


def _build_graph():
    g = StateGraph(EngineerState)
    g.add_node("retrieve_regulations", _retrieve_regulations)
    g.add_node("validate_legality", _validate_legality)
    g.add_node("build_race_situation", _build_race_situation)
    g.add_node("generate_command", _generate_command)

    g.set_entry_point("retrieve_regulations")
    g.add_edge("retrieve_regulations", "validate_legality")
    g.add_edge("validate_legality", "build_race_situation")
    g.add_edge("build_race_situation", "generate_command")
    g.add_edge("generate_command", END)
    return g.compile()


_graph = _build_graph()


async def run_race_engineer_agent(request: Any) -> dict[str, Any]:
    ctx = request.context
    session_key = ctx.get("session_key")
    driver_number = request.driver_number or ctx.get("driver_number")

    if not session_key or not driver_number:
        raise ValueError("race_engineer_agent requires session_key and driver_number")

    initial: EngineerState = {
        "session_key": int(session_key),
        "driver_number": int(driver_number),
        "query": request.query,
        "regulation_passages": [],
        "legality_check": {},
        "race_situation": {},
        "command": {},
        "error": None,
    }

    final = await _graph.ainvoke(initial)
    return {
        "agent": "race_engineer_agent",
        "race_situation": final.get("race_situation"),
        "regulation_passages": final.get("regulation_passages", [])[:3],
        "legality_check": final.get("legality_check"),
        "command": final.get("command"),
        "confidence": final.get("command", {}).get("confidence", 0.0),
    }


registry.register_agent(AgentDescriptor(
    name="race_engineer_agent",
    description="Race engineer: RAG regulations, explainable commands",
    intents=["engineer", "command", "regulation", "radio", "instruction", "legal", "fia"],
    handler=run_race_engineer_agent,
    tools=["query_regulations", "validate_strategy_legality"],
))
