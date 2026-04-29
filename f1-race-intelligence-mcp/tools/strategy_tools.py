"""Strategy analysis tools: undercut/overcut detection, pit windows."""
from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

from tools.openf1_client import get_stints, get_pit, get_intervals, get_position, get_laps
from mcp_server.registry import registry, ToolDescriptor

logger = logging.getLogger(__name__)

# Approximate pit-lane time loss by circuit (seconds)
PIT_LOSS_ESTIMATES: dict[str, float] = {
    "default": 22.0,
    "monaco": 28.0,
    "singapore": 26.0,
    "hungary": 24.0,
    "silverstone": 21.0,
    "monza": 20.0,
}


async def detect_undercut_opportunity(
    session_key: int,
    driver_number: int,
    target_driver_number: int,
    circuit: str = "default",
) -> dict[str, Any]:
    """
    Detect if driver_number can undercut target_driver_number.
    Uses current gap, tire age delta, and pit-loss estimate.
    """
    intervals = await get_intervals(session_key)
    stints_self = await get_stints(session_key, driver_number)
    stints_target = await get_stints(session_key, target_driver_number)

    if not intervals or not stints_self or not stints_target:
        raise ValueError("Insufficient data for undercut analysis")

    # Latest gap between the two drivers
    gap_s = _extract_gap(intervals, driver_number, target_driver_number)
    pit_loss = PIT_LOSS_ESTIMATES.get(circuit.lower(), PIT_LOSS_ESTIMATES["default"])

    # Current tire age
    self_age = _current_tire_age(stints_self)
    target_age = _current_tire_age(stints_target)
    age_delta = target_age - self_age  # positive = target is older

    # Simplified undercut model:
    # Undercut viable if gap < pit_loss AND target tire is significantly older
    undercut_viable = gap_s < pit_loss and age_delta > 3
    expected_gain_s = max(0.0, age_delta * 0.08 - gap_s)  # ~0.08s/lap deg advantage

    return {
        "driver_number": driver_number,
        "target_driver_number": target_driver_number,
        "current_gap_s": round(gap_s, 3),
        "pit_loss_estimate_s": pit_loss,
        "self_tire_age_laps": self_age,
        "target_tire_age_laps": target_age,
        "tire_age_delta_laps": age_delta,
        "undercut_viable": undercut_viable,
        "expected_gain_s": round(expected_gain_s, 3),
        "recommendation": "undercut" if undercut_viable else "stay_out",
    }


async def simulate_overcut(
    session_key: int,
    driver_number: int,
    target_driver_number: int,
    laps_to_extend: int = 3,
    circuit: str = "default",
) -> dict[str, Any]:
    """
    Simulate overcut: stay out N laps while target pits, then pit.
    """
    intervals = await get_intervals(session_key)
    stints_self = await get_stints(session_key, driver_number)
    stints_target = await get_stints(session_key, target_driver_number)
    laps_self = await get_laps(session_key, driver_number)

    if not intervals or not stints_self or not stints_target:
        raise ValueError("Insufficient data for overcut simulation")

    gap_s = _extract_gap(intervals, driver_number, target_driver_number)
    pit_loss = PIT_LOSS_ESTIMATES.get(circuit.lower(), PIT_LOSS_ESTIMATES["default"])

    # Estimate pace delta on old vs new tires
    self_age = _current_tire_age(stints_self)
    deg_rate = _estimate_deg_rate(laps_self)

    # Time lost by staying out N laps on degraded tires
    time_lost_staying = deg_rate * laps_to_extend

    # Target pits now: they lose pit_loss but gain fresh tires
    # Overcut works if gap > pit_loss - time_lost_staying
    overcut_viable = gap_s > (pit_loss - time_lost_staying)

    return {
        "driver_number": driver_number,
        "target_driver_number": target_driver_number,
        "current_gap_s": round(gap_s, 3),
        "laps_to_extend": laps_to_extend,
        "estimated_time_lost_s": round(time_lost_staying, 3),
        "pit_loss_estimate_s": pit_loss,
        "overcut_viable": overcut_viable,
        "recommendation": "overcut" if overcut_viable else "pit_now",
    }


async def compute_pit_window(
    session_key: int,
    driver_number: int,
    total_laps: int,
    circuit: str = "default",
) -> dict[str, Any]:
    """
    Compute optimal pit window based on tire degradation and race length.
    """
    stints = await get_stints(session_key, driver_number)
    laps = await get_laps(session_key, driver_number)

    if not stints or not laps:
        raise ValueError("Insufficient data for pit window computation")

    current_lap = _current_lap(laps)
    tire_age = _current_tire_age(stints)
    deg_rate = _estimate_deg_rate(laps)
    pit_loss = PIT_LOSS_ESTIMATES.get(circuit.lower(), PIT_LOSS_ESTIMATES["default"])

    # Optimal stop: when cumulative deg loss equals pit_loss
    # deg_rate * (age + x) = pit_loss => x = pit_loss/deg_rate - age
    if deg_rate > 0:
        laps_until_optimal = max(0, int(pit_loss / deg_rate) - tire_age)
    else:
        laps_until_optimal = total_laps - current_lap

    optimal_lap = current_lap + laps_until_optimal
    window_open = max(current_lap + 1, optimal_lap - 3)
    window_close = min(total_laps - 5, optimal_lap + 3)

    return {
        "driver_number": driver_number,
        "current_lap": current_lap,
        "tire_age_laps": tire_age,
        "deg_rate_s_per_lap": round(deg_rate, 4),
        "pit_loss_s": pit_loss,
        "optimal_pit_lap": optimal_lap,
        "pit_window_open": window_open,
        "pit_window_close": window_close,
        "laps_remaining": total_laps - current_lap,
    }


# ── helpers ──────────────────────────────────────────────────────────────────

def _extract_gap(intervals: list[dict], driver: int, target: int) -> float:
    """Extract gap in seconds between two drivers from intervals data."""
    driver_interval = None
    target_interval = None
    for rec in reversed(intervals):
        dn = int(rec.get("driver_number", -1))
        if dn == driver and driver_interval is None:
            driver_interval = rec
        if dn == target and target_interval is None:
            target_interval = rec
        if driver_interval and target_interval:
            break

    if not driver_interval or not target_interval:
        return 0.0

    def _parse(val: Any) -> float:
        if val is None:
            return 0.0
        try:
            return float(str(val).replace("+", ""))
        except (ValueError, TypeError):
            return 0.0

    return abs(_parse(driver_interval.get("gap_to_leader")) - _parse(target_interval.get("gap_to_leader")))


def _current_tire_age(stints: list[dict]) -> int:
    if not stints:
        return 0
    latest = max(stints, key=lambda s: int(s.get("stint_number", 0)))
    lap_start = int(latest.get("lap_start", 1))
    lap_end = latest.get("lap_end")
    if lap_end:
        return int(lap_end) - lap_start
    return 0


def _current_lap(laps: list[dict]) -> int:
    if not laps:
        return 0
    return max(int(l.get("lap_number", 0)) for l in laps)


def _estimate_deg_rate(laps: list[dict]) -> float:
    """Estimate degradation rate (s/lap) from recent lap times."""
    df = pd.DataFrame(laps)
    if "lap_duration" not in df.columns:
        return 0.08
    df["lap_duration"] = pd.to_numeric(df["lap_duration"], errors="coerce")
    df = df.dropna(subset=["lap_duration"])
    if len(df) < 5:
        return 0.08
    recent = df.tail(10)["lap_duration"].tolist()
    x = np.arange(len(recent), dtype=float)
    slope = float(np.polyfit(x, recent, 1)[0])
    return max(0.0, slope)


# Register tools
registry.register_tool(ToolDescriptor(
    name="detect_undercut_opportunity",
    description="Detect undercut opportunity between two drivers",
    handler=detect_undercut_opportunity,
))
registry.register_tool(ToolDescriptor(
    name="simulate_overcut",
    description="Simulate overcut strategy viability",
    handler=simulate_overcut,
))
registry.register_tool(ToolDescriptor(
    name="compute_pit_window",
    description="Compute optimal pit window for a driver",
    handler=compute_pit_window,
))
