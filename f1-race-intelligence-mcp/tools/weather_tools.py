"""Weather data tools from OpenF1 weather endpoint."""
from __future__ import annotations

import logging
from typing import Any

import pandas as pd

from tools.openf1_client import get_weather
from mcp_server.registry import registry, ToolDescriptor

logger = logging.getLogger(__name__)


async def get_weather_summary(session_key: int) -> dict[str, Any]:
    """Aggregate weather data for a session into a strategic summary."""
    records = await get_weather(session_key)
    if not records:
        raise ValueError(f"No weather data for session {session_key}")

    df = pd.DataFrame(records)
    numeric = ["air_temperature", "track_temperature", "humidity", "wind_speed", "rainfall"]
    for col in numeric:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    summary: dict[str, Any] = {"session_key": session_key, "data_points": len(df)}

    for col in numeric:
        if col in df.columns and not df[col].isna().all():
            summary[col] = {
                "min": round(float(df[col].min()), 2),
                "max": round(float(df[col].max()), 2),
                "mean": round(float(df[col].mean()), 2),
                "latest": round(float(df[col].iloc[-1]), 2),
            }

    # Rain flag
    if "rainfall" in df.columns:
        summary["rain_detected"] = bool((df["rainfall"] > 0).any())
        summary["wet_conditions"] = bool((df["rainfall"] > 1.0).any())

    # Track temperature strategy implication
    if "track_temperature" in df.columns:
        track_temp = float(df["track_temperature"].mean())
        if track_temp > 45:
            summary["tire_strategy_implication"] = "high_deg_expected_hard_preferred"
        elif track_temp < 25:
            summary["tire_strategy_implication"] = "low_deg_softs_viable"
        else:
            summary["tire_strategy_implication"] = "moderate_conditions"

    return summary


async def get_weather_trend(session_key: int) -> dict[str, Any]:
    """Detect weather trend (improving/worsening) over the session."""
    records = await get_weather(session_key)
    if not records:
        raise ValueError(f"No weather data for session {session_key}")

    df = pd.DataFrame(records)
    if "rainfall" in df.columns:
        df["rainfall"] = pd.to_numeric(df["rainfall"], errors="coerce").fillna(0)
        first_half = df["rainfall"].iloc[: len(df) // 2].mean()
        second_half = df["rainfall"].iloc[len(df) // 2 :].mean()
        if second_half > first_half + 0.5:
            rain_trend = "worsening"
        elif second_half < first_half - 0.5:
            rain_trend = "improving"
        else:
            rain_trend = "stable"
    else:
        rain_trend = "unknown"

    return {
        "session_key": session_key,
        "rain_trend": rain_trend,
        "latest_rainfall_mm": float(df["rainfall"].iloc[-1]) if "rainfall" in df.columns else 0.0,
    }


# Register tools
registry.register_tool(ToolDescriptor(
    name="get_weather_summary",
    description="Aggregate weather summary with strategy implications",
    handler=get_weather_summary,
))
registry.register_tool(ToolDescriptor(
    name="get_weather_trend",
    description="Detect weather trend over the session",
    handler=get_weather_trend,
))
