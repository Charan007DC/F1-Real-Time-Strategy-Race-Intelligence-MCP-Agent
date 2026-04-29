"""Pit stop analysis tools."""
from __future__ import annotations

import logging
from typing import Any

import pandas as pd

from tools.openf1_client import get_pit, get_stints
from mcp_server.registry import registry, ToolDescriptor

logger = logging.getLogger(__name__)


async def get_pit_stop_analysis(session_key: int) -> dict[str, Any]:
    """Analyse pit stop durations and timing for all drivers."""
    pits = await get_pit(session_key)
    if not pits:
        raise ValueError(f"No pit data for session {session_key}")

    df = pd.DataFrame(pits)
    if "pit_duration" in df.columns:
        df["pit_duration"] = pd.to_numeric(df["pit_duration"], errors="coerce")

    per_driver: dict[int, list[dict]] = {}
    for _, row in df.iterrows():
        dn = int(row.get("driver_number", 0))
        per_driver.setdefault(dn, []).append({
            "lap": row.get("lap_number"),
            "duration_s": row.get("pit_duration"),
            "date": row.get("date"),
        })

    summary = []
    for dn, stops in per_driver.items():
        durations = [s["duration_s"] for s in stops if s["duration_s"] is not None]
        summary.append({
            "driver_number": dn,
            "stop_count": len(stops),
            "stops": stops,
            "fastest_stop_s": min(durations) if durations else None,
            "avg_stop_s": round(sum(durations) / len(durations), 3) if durations else None,
        })

    return {
        "session_key": session_key,
        "total_stops": len(pits),
        "drivers": summary,
    }


async def get_driver_pit_history(session_key: int, driver_number: int) -> dict[str, Any]:
    """Return pit stop history for a specific driver."""
    pits = await get_pit(session_key, driver_number)
    stints = await get_stints(session_key, driver_number)

    stops = []
    for p in pits:
        stops.append({
            "lap": p.get("lap_number"),
            "duration_s": p.get("pit_duration"),
            "date": p.get("date"),
        })

    return {
        "driver_number": driver_number,
        "session_key": session_key,
        "pit_stops": stops,
        "stop_count": len(stops),
        "stints": stints,
    }


# Register tools
registry.register_tool(ToolDescriptor(
    name="get_pit_stop_analysis",
    description="Full pit stop analysis for all drivers in a session",
    handler=get_pit_stop_analysis,
))
registry.register_tool(ToolDescriptor(
    name="get_driver_pit_history",
    description="Pit stop history for a specific driver",
    handler=get_driver_pit_history,
))
