"""Race control message parsing and safety car / VSC detection."""
from __future__ import annotations

import logging
import re
from typing import Any

from tools.openf1_client import get_race_control
from mcp_server.registry import registry, ToolDescriptor

logger = logging.getLogger(__name__)

SAFETY_CAR_KEYWORDS = ["safety car", "sc deployed", "safety car deployed"]
VSC_KEYWORDS = ["virtual safety car", "vsc deployed", "vsc"]
INCIDENT_KEYWORDS = ["incident", "investigation", "penalty", "collision", "off track"]
RED_FLAG_KEYWORDS = ["red flag", "race suspended"]


async def get_safety_car_periods(session_key: int) -> dict[str, Any]:
    """Parse race control messages to identify SC/VSC periods."""
    messages = await get_race_control(session_key)
    if not messages:
        return {"session_key": session_key, "sc_periods": [], "vsc_periods": [], "red_flags": []}

    sc_periods: list[dict] = []
    vsc_periods: list[dict] = []
    red_flags: list[dict] = []

    for msg in messages:
        text = str(msg.get("message", "")).lower()
        lap = msg.get("lap_number")
        ts = msg.get("date")

        if any(kw in text for kw in SAFETY_CAR_KEYWORDS):
            sc_periods.append({"lap": lap, "timestamp": ts, "message": msg.get("message")})
        elif any(kw in text for kw in VSC_KEYWORDS):
            vsc_periods.append({"lap": lap, "timestamp": ts, "message": msg.get("message")})
        elif any(kw in text for kw in RED_FLAG_KEYWORDS):
            red_flags.append({"lap": lap, "timestamp": ts, "message": msg.get("message")})

    return {
        "session_key": session_key,
        "total_messages": len(messages),
        "sc_periods": sc_periods,
        "vsc_periods": vsc_periods,
        "red_flags": red_flags,
        "sc_count": len(sc_periods),
        "vsc_count": len(vsc_periods),
    }


async def get_incidents(session_key: int) -> dict[str, Any]:
    """Extract incident and penalty messages from race control."""
    messages = await get_race_control(session_key)
    if not messages:
        return {"session_key": session_key, "incidents": []}

    incidents = []
    for msg in messages:
        text = str(msg.get("message", "")).lower()
        if any(kw in text for kw in INCIDENT_KEYWORDS):
            incidents.append({
                "lap": msg.get("lap_number"),
                "timestamp": msg.get("date"),
                "category": msg.get("category"),
                "flag": msg.get("flag"),
                "message": msg.get("message"),
                "driver_number": msg.get("driver_number"),
            })

    return {
        "session_key": session_key,
        "incident_count": len(incidents),
        "incidents": incidents,
    }


async def get_flag_history(session_key: int) -> dict[str, Any]:
    """Return chronological flag history for the session."""
    messages = await get_race_control(session_key)
    flags = [
        {
            "lap": m.get("lap_number"),
            "timestamp": m.get("date"),
            "flag": m.get("flag"),
            "message": m.get("message"),
        }
        for m in messages
        if m.get("flag")
    ]
    return {"session_key": session_key, "flags": flags}


# Register tools
registry.register_tool(ToolDescriptor(
    name="get_safety_car_periods",
    description="Identify safety car and VSC periods from race control",
    handler=get_safety_car_periods,
))
registry.register_tool(ToolDescriptor(
    name="get_incidents",
    description="Extract incidents and penalties from race control messages",
    handler=get_incidents,
))
registry.register_tool(ToolDescriptor(
    name="get_flag_history",
    description="Chronological flag history for a session",
    handler=get_flag_history,
))
