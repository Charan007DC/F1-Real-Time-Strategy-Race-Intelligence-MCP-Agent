"""Threat scoring model for competitor analysis."""
from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def compute_threat_score(
    driver_number: int,
    intervals: list[dict],
    stints: list[dict],
    pit_history: list[dict],
    positions: list[dict],
) -> dict[str, Any]:
    """
    Compute a threat score (0-1) for a competitor driver.
    Factors: gap trend, tire age, pit probability, position trend.
    """
    gap_trend = _gap_trend(driver_number, intervals)
    tire_age = _tire_age(stints)
    pit_prob = _pit_probability(stints, pit_history)
    pos_trend = _position_trend(driver_number, positions)

    # Weighted threat score
    # Closer gap + older tires + high pit prob + improving position = higher threat
    score = (
        0.35 * (1.0 - min(gap_trend["normalised_gap"], 1.0))
        + 0.25 * min(tire_age / 30.0, 1.0)
        + 0.25 * pit_prob
        + 0.15 * pos_trend["improvement_score"]
    )

    return {
        "driver_number": driver_number,
        "threat_score": round(float(score), 4),
        "threat_level": _classify_threat(score),
        "gap_analysis": gap_trend,
        "tire_age_laps": tire_age,
        "pit_probability": round(pit_prob, 4),
        "position_trend": pos_trend,
    }


def _gap_trend(driver_number: int, intervals: list[dict]) -> dict[str, Any]:
    """Extract gap to leader and trend for a driver."""
    driver_intervals = [
        r for r in intervals if int(r.get("driver_number", -1)) == driver_number
    ]
    if not driver_intervals:
        return {"current_gap_s": None, "normalised_gap": 1.0, "trend": "unknown"}

    gaps = []
    for r in driver_intervals[-10:]:
        val = r.get("gap_to_leader")
        if val is not None:
            try:
                gaps.append(float(str(val).replace("+", "")))
            except (ValueError, TypeError):
                pass

    if not gaps:
        return {"current_gap_s": None, "normalised_gap": 1.0, "trend": "unknown"}

    current = gaps[-1]
    trend = "stable"
    if len(gaps) >= 3:
        slope = float(np.polyfit(range(len(gaps)), gaps, 1)[0])
        trend = "closing" if slope < -0.1 else ("falling_back" if slope > 0.1 else "stable")

    return {
        "current_gap_s": round(current, 3),
        "normalised_gap": min(current / 60.0, 1.0),  # normalise to 60s window
        "trend": trend,
    }


def _tire_age(stints: list[dict]) -> int:
    if not stints:
        return 0
    latest = max(stints, key=lambda s: int(s.get("stint_number", 0)))
    lap_start = int(latest.get("lap_start", 1))
    lap_end = latest.get("lap_end")
    return (int(lap_end) - lap_start) if lap_end else 0


def _pit_probability(stints: list[dict], pit_history: list[dict]) -> float:
    """Estimate probability of pitting soon based on tire age and historical patterns."""
    if not stints:
        return 0.5
    latest = max(stints, key=lambda s: int(s.get("stint_number", 0)))
    compound = latest.get("compound", "MEDIUM").upper()
    age = _tire_age(stints)

    # Typical stint lengths by compound
    typical_lengths = {"SOFT": 20, "MEDIUM": 30, "HARD": 40, "INTERMEDIATE": 25, "WET": 20}
    typical = typical_lengths.get(compound, 30)

    # Sigmoid probability: increases as tire age approaches typical length
    x = age / typical
    prob = 1.0 / (1.0 + np.exp(-8 * (x - 0.85)))
    return float(prob)


def _position_trend(driver_number: int, positions: list[dict]) -> dict[str, Any]:
    """Detect if a driver is gaining or losing positions."""
    driver_positions = [
        int(r.get("position", 20))
        for r in positions
        if int(r.get("driver_number", -1)) == driver_number
    ]
    if len(driver_positions) < 3:
        return {"current_position": driver_positions[-1] if driver_positions else None, "improvement_score": 0.5}

    recent = driver_positions[-10:]
    slope = float(np.polyfit(range(len(recent)), recent, 1)[0])
    # Negative slope = improving (lower position number = better)
    improvement_score = max(0.0, min(1.0, 0.5 - slope * 0.1))

    return {
        "current_position": recent[-1],
        "improvement_score": round(improvement_score, 4),
        "trend": "gaining" if slope < -0.2 else ("losing" if slope > 0.2 else "stable"),
    }


def _classify_threat(score: float) -> str:
    if score >= 0.7:
        return "critical"
    elif score >= 0.5:
        return "high"
    elif score >= 0.3:
        return "medium"
    return "low"
