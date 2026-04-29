"""Strategy Decision Agent — undercut/overcut detection + Monte Carlo engine."""
from __future__ import annotations

import json
import logging
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from mcp_server.registry import registry, AgentDescriptor
from model_gateway import chat
from tools.strategy_tools import detect_undercut_opportunity, simulate_overcut, compute_pit_window
from tools.pit_tools import get_pit_stop_analysis
from tools.openf1_client import get_stints, get_laps
from agents.strategy_agent.monte_carlo import StopStrategy, compare_strategies

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an F1 race strategist. Analyse the provided strategy data and
produce a structured JSON response with keys:
- summary: one-paragraph strategic assessment
- recommended_strategy: the best strategy option
- key_risks: list of risks
- alternative_strategies: list of alternatives
- confidence: float 0-1
Base all conclusions strictly on the data provided."""


class StrategyState(TypedDict):
    session_key: int
    driver_number: int
    target_driver_number: int | None
    total_laps: int
    circuit: str
    query: str
    undercut_analysis: dict
    overcut_analysis: dict
    pit_window: dict
    pit_history: dict
    monte_carlo_results: list
    reasoning: dict
    error: str | None


async def _fetch_undercut(state: StrategyState) -> StrategyState:
    if state.get("target_driver_number"):
        try:
            state["undercut_analysis"] = await detect_undercut_opportunity(
                state["session_key"],
                state["driver_number"],
                state["target_driver_number"],
                state.get("circuit", "default"),
            )
        except Exception as exc:
            logger.warning("Undercut analysis failed: %s", exc)
            state["undercut_analysis"] = {}
    return state


async def _fetch_overcut(state: StrategyState) -> StrategyState:
    if state.get("target_driver_number"):
        try:
            state["overcut_analysis"] = await simulate_overcut(
                state["session_key"],
                state["driver_number"],
                state["target_driver_number"],
                circuit=state.get("circuit", "default"),
            )
        except Exception as exc:
            logger.warning("Overcut simulation failed: %s", exc)
            state["overcut_analysis"] = {}
    return state


async def _fetch_pit_window(state: StrategyState) -> StrategyState:
    try:
        state["pit_window"] = await compute_pit_window(
            state["session_key"],
            state["driver_number"],
            state["total_laps"],
            state.get("circuit", "default"),
        )
    except Exception as exc:
        logger.warning("Pit window computation failed: %s", exc)
        state["pit_window"] = {}
    return state


async def _fetch_pit_history(state: StrategyState) -> StrategyState:
    try:
        state["pit_history"] = await get_pit_stop_analysis(state["session_key"])
    except Exception as exc:
        logger.warning("Pit history fetch failed: %s", exc)
        state["pit_history"] = {}
    return state


async def _run_monte_carlo(state: StrategyState) -> StrategyState:
    """Build candidate strategies from real stint data and run MC simulation."""
    try:
        import pandas as pd

        stints = await get_stints(state["session_key"], state["driver_number"])
        laps = await get_laps(state["session_key"], state["driver_number"])

        df = pd.DataFrame(laps)
        df["lap_duration"] = pd.to_numeric(
            df.get("lap_duration", pd.Series(dtype=float)), errors="coerce"
        )
        df = df.dropna(subset=["lap_duration"])
        base_lap = float(df["lap_duration"].median()) if not df.empty else 90.0

        current_compound = "MEDIUM"
        if stints:
            latest = max(stints, key=lambda s: int(s.get("stint_number", 0)))
            current_compound = latest.get("compound", "MEDIUM").upper()

        pit_window = state.get("pit_window", {})
        optimal_lap = pit_window.get("optimal_pit_lap", state["total_laps"] // 2)
        total_laps = state["total_laps"]

        candidates = [
            StopStrategy(compounds=[current_compound, "HARD"], stop_laps=[optimal_lap]),
            StopStrategy(compounds=[current_compound, "MEDIUM"], stop_laps=[optimal_lap]),
            StopStrategy(
                compounds=[current_compound, "SOFT", "HARD"],
                stop_laps=[optimal_lap - 10, optimal_lap + 10],
            ),
            StopStrategy(compounds=[current_compound, "SOFT"], stop_laps=[optimal_lap + 5]),
        ]

        state["monte_carlo_results"] = compare_strategies(
            candidates, total_laps, base_lap, n_simulations=300
        )
    except Exception as exc:
        logger.exception("Monte Carlo simulation failed: %s", exc)
        state["monte_carlo_results"] = []
    return state


async def _reason(state: StrategyState) -> StrategyState:
    data = {
        "undercut": state.get("undercut_analysis"),
        "overcut": state.get("overcut_analysis"),
        "pit_window": state.get("pit_window"),
        "monte_carlo_top3": state.get("monte_carlo_results", [])[:3],
    }
    try:
        response = await chat(
            agent_role="strategy",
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
        logger.exception("Strategy reasoning failed: %s", exc)
        state["reasoning"] = {
            "summary": "Reasoning unavailable",
            "confidence": 0.0,
            "error": str(exc),
        }
    return state


def _build_graph():
    g = StateGraph(StrategyState)
    g.add_node("fetch_undercut", _fetch_undercut)
    g.add_node("fetch_overcut", _fetch_overcut)
    g.add_node("fetch_pit_window", _fetch_pit_window)
    g.add_node("fetch_pit_history", _fetch_pit_history)
    g.add_node("run_monte_carlo", _run_monte_carlo)
    g.add_node("reason", _reason)

    g.set_entry_point("fetch_undercut")
    g.add_edge("fetch_undercut", "fetch_overcut")
    g.add_edge("fetch_overcut", "fetch_pit_window")
    g.add_edge("fetch_pit_window", "fetch_pit_history")
    g.add_edge("fetch_pit_history", "run_monte_carlo")
    g.add_edge("run_monte_carlo", "reason")
    g.add_edge("reason", END)
    return g.compile()


_graph = _build_graph()


async def run_strategy_agent(request: Any) -> dict[str, Any]:
    ctx = request.context
    session_key = ctx.get("session_key")
    driver_number = request.driver_number or ctx.get("driver_number")
    if not session_key or not driver_number:
        raise ValueError("strategy_agent requires session_key and driver_number")

    initial: StrategyState = {
        "session_key": int(session_key),
        "driver_number": int(driver_number),
        "target_driver_number": ctx.get("target_driver_number"),
        "total_laps": int(ctx.get("total_laps", 57)),
        "circuit": ctx.get("circuit", "default"),
        "query": request.query,
        "undercut_analysis": {},
        "overcut_analysis": {},
        "pit_window": {},
        "pit_history": {},
        "monte_carlo_results": [],
        "reasoning": {},
        "error": None,
    }

    final = await _graph.ainvoke(initial)
    return {
        "agent": "strategy_agent",
        "undercut_analysis": final.get("undercut_analysis"),
        "overcut_analysis": final.get("overcut_analysis"),
        "pit_window": final.get("pit_window"),
        "monte_carlo_top_strategies": final.get("monte_carlo_results", [])[:3],
        "reasoning": final.get("reasoning"),
        "confidence": final.get("reasoning", {}).get("confidence", 0.0),
    }


registry.register_agent(AgentDescriptor(
    name="strategy_agent",
    description="Race strategy: undercut, overcut, pit windows, Monte Carlo",
    intents=["strategy", "undercut", "overcut", "pit", "stop", "compound", "tire strategy"],
    handler=run_strategy_agent,
    tools=["detect_undercut_opportunity", "simulate_overcut", "compute_pit_window"],
))
