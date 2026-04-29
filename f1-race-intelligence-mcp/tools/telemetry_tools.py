"""Telemetry analysis tools backed by OpenF1 car_data and laps endpoints."""
from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from tools.openf1_client import get_car_data, get_laps, get_stints, get_location
from mcp_server.registry import registry, ToolDescriptor

logger = logging.getLogger(__name__)


async def analyze_pace(session_key: int, driver_number: int) -> dict[str, Any]:
    """Compute lap-time statistics and pace trend for a driver."""
    laps = await get_laps(session_key, driver_number)
    if not laps:
        raise ValueError(f"No lap data for driver {driver_number} in session {session_key}")

    df = pd.DataFrame(laps)
    df = df[df["lap_duration"].notna()].copy()
    df["lap_duration"] = pd.to_numeric(df["lap_duration"], errors="coerce")
    df = df.dropna(subset=["lap_duration"])

    if df.empty:
        raise ValueError("No valid lap durations found")

    stats = {
        "driver_number": driver_number,
        "session_key": session_key,
        "lap_count": int(len(df)),
        "best_lap_s": float(df["lap_duration"].min()),
        "mean_lap_s": float(df["lap_duration"].mean()),
        "std_lap_s": float(df["lap_duration"].std()),
        "pace_trend": _compute_pace_trend(df["lap_duration"].tolist()),
        "sector_analysis": _sector_analysis(df),
    }
    return stats


def _compute_pace_trend(lap_times: list[float]) -> str:
    """Linear regression slope to determine if pace is improving/degrading."""
    if len(lap_times) < 3:
        return "insufficient_data"
    x = np.arange(len(lap_times), dtype=float)
    slope = float(np.polyfit(x, lap_times, 1)[0])
    if slope < -0.05:
        return "improving"
    elif slope > 0.05:
        return "degrading"
    return "stable"


def _sector_analysis(df: pd.DataFrame) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for sector in ["duration_sector_1", "duration_sector_2", "duration_sector_3"]:
        if sector in df.columns:
            col = pd.to_numeric(df[sector], errors="coerce").dropna()
            if not col.empty:
                result[sector] = {
                    "best": float(col.min()),
                    "mean": float(col.mean()),
                    "worst": float(col.max()),
                }
    return result


async def analyze_tire_degradation(session_key: int, driver_number: int) -> dict[str, Any]:
    """Estimate tire degradation from stint lap-time progression."""
    stints = await get_stints(session_key, driver_number)
    laps = await get_laps(session_key, driver_number)

    if not stints or not laps:
        raise ValueError("Insufficient data for tire degradation analysis")

    laps_df = pd.DataFrame(laps)
    laps_df["lap_duration"] = pd.to_numeric(laps_df["lap_duration"], errors="coerce")
    laps_df = laps_df.dropna(subset=["lap_duration", "lap_number"])
    laps_df["lap_number"] = laps_df["lap_number"].astype(int)

    degradation_per_stint = []
    for stint in stints:
        lap_start = int(stint.get("lap_start", 0))
        lap_end = int(stint.get("lap_end", 0))
        compound = stint.get("compound", "UNKNOWN")

        stint_laps = laps_df[
            (laps_df["lap_number"] >= lap_start) & (laps_df["lap_number"] <= lap_end)
        ]["lap_duration"].tolist()

        if len(stint_laps) < 3:
            continue

        x = np.arange(len(stint_laps), dtype=float)
        slope = float(np.polyfit(x, stint_laps, 1)[0])
        degradation_per_stint.append(
            {
                "stint_number": stint.get("stint_number"),
                "compound": compound,
                "lap_start": lap_start,
                "lap_end": lap_end,
                "laps_on_tire": len(stint_laps),
                "deg_rate_s_per_lap": round(slope, 4),
                "severity": _classify_degradation(slope),
            }
        )

    return {
        "driver_number": driver_number,
        "session_key": session_key,
        "stints": degradation_per_stint,
    }


def _classify_degradation(slope: float) -> str:
    if slope < 0.05:
        return "low"
    elif slope < 0.15:
        return "medium"
    return "high"


async def analyze_ers_usage(session_key: int, driver_number: int) -> dict[str, Any]:
    """Analyse ERS deployment from car_data (n_drs, rpm, speed, throttle)."""
    car_data = await get_car_data(session_key, driver_number)
    if not car_data:
        raise ValueError(f"No car data for driver {driver_number}")

    df = pd.DataFrame(car_data)
    numeric_cols = ["rpm", "speed", "throttle", "brake", "drs", "n_gear"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    result: dict[str, Any] = {
        "driver_number": driver_number,
        "session_key": session_key,
        "data_points": len(df),
    }

    if "drs" in df.columns:
        drs_active = df["drs"].isin([10, 12, 14]).sum()
        result["drs_activation_count"] = int(drs_active)
        result["drs_usage_pct"] = round(float(drs_active / len(df) * 100), 2)

    if "throttle" in df.columns:
        result["full_throttle_pct"] = round(
            float((df["throttle"] >= 98).sum() / len(df) * 100), 2
        )
        result["avg_throttle"] = round(float(df["throttle"].mean()), 2)

    if "speed" in df.columns:
        result["top_speed_kmh"] = float(df["speed"].max())
        result["avg_speed_kmh"] = round(float(df["speed"].mean()), 2)

    return result


async def sector_performance(session_key: int, driver_number: int) -> dict[str, Any]:
    """Return best/mean sector times and theoretical best lap."""
    laps = await get_laps(session_key, driver_number)
    if not laps:
        raise ValueError("No lap data")

    df = pd.DataFrame(laps)
    sectors = {}
    theoretical_best = 0.0

    for s in [1, 2, 3]:
        col = f"duration_sector_{s}"
        if col in df.columns:
            vals = pd.to_numeric(df[col], errors="coerce").dropna()
            if not vals.empty:
                best = float(vals.min())
                sectors[f"sector_{s}"] = {
                    "best_s": best,
                    "mean_s": round(float(vals.mean()), 4),
                }
                theoretical_best += best

    return {
        "driver_number": driver_number,
        "session_key": session_key,
        "sectors": sectors,
        "theoretical_best_lap_s": round(theoretical_best, 4),
    }


# Register tools
registry.register_tool(ToolDescriptor(
    name="analyze_pace",
    description="Lap-time pace analysis for a driver",
    handler=analyze_pace,
))
registry.register_tool(ToolDescriptor(
    name="analyze_tire_degradation",
    description="Tire degradation rate per stint",
    handler=analyze_tire_degradation,
))
registry.register_tool(ToolDescriptor(
    name="analyze_ers_usage",
    description="ERS and DRS usage analysis from car telemetry",
    handler=analyze_ers_usage,
))
registry.register_tool(ToolDescriptor(
    name="sector_performance",
    description="Sector time breakdown and theoretical best lap",
    handler=sector_performance,
))
