"""Risk modelling for safety car, incidents, and weather events."""
from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)

# Historical SC probability by circuit (from public F1 statistics)
CIRCUIT_SC_BASE_RATE: dict[str, float] = {
    "monaco": 0.82,
    "singapore": 0.78,
    "baku": 0.75,
    "brazil": 0.65,
    "silverstone": 0.45,
    "monza": 0.40,
    "spa": 0.55,
    "default": 0.50,
}


def compute_safety_car_probability(
    race_control_messages: list[dict],
    weather_data: list[dict],
    circuit: str = "default",
    current_lap: int = 1,
    total_laps: int = 57,
) -> dict[str, Any]:
    """
    Estimate probability of a safety car in the remaining race.
    Uses base circuit rate, current incident count, and weather conditions.
    """
    base_rate = CIRCUIT_SC_BASE_RATE.get(circuit.lower(), CIRCUIT_SC_BASE_RATE["default"])

    # Count incidents so far
    incident_keywords = ["incident", "collision", "off track", "safety car", "vsc"]
    incident_count = sum(
        1 for m in race_control_messages
        if any(kw in str(m.get("message", "")).lower() for kw in incident_keywords)
    )

    # Weather factor
    rain_factor = 1.0
    if weather_data:
        df = pd.DataFrame(weather_data)
        if "rainfall" in df.columns:
            rainfall = pd.to_numeric(df["rainfall"], errors="coerce").fillna(0)
            if rainfall.mean() > 1.0:
                rain_factor = 1.4
            elif rainfall.mean() > 0.1:
                rain_factor = 1.2

    # Laps remaining factor: more laps = more opportunity for SC
    laps_remaining = max(0, total_laps - current_lap)
    laps_factor = min(1.0, laps_remaining / total_laps)

    # Bayesian update: each incident increases probability
    incident_boost = min(0.3, incident_count * 0.05)

    probability = min(0.95, (base_rate * laps_factor * rain_factor) + incident_boost)

    return {
        "circuit": circuit,
        "base_rate": base_rate,
        "incident_count_so_far": incident_count,
        "rain_factor": rain_factor,
        "laps_remaining": laps_remaining,
        "sc_probability": round(float(probability), 4),
        "risk_level": _classify_risk(probability),
    }


def compute_incident_risk(
    race_control_messages: list[dict],
    intervals: list[dict],
    current_lap: int,
) -> dict[str, Any]:
    """
    Model incident risk based on message history and gap clustering.
    Tight gaps between cars increase collision probability.
    """
    # Count recent incidents (last 10 laps)
    recent_incidents = [
        m for m in race_control_messages
        if m.get("lap_number") and int(m.get("lap_number", 0)) >= current_lap - 10
        and any(kw in str(m.get("message", "")).lower() for kw in ["incident", "collision"])
    ]

    # Gap clustering: count pairs of cars within 1 second
    close_pairs = 0
    if intervals:
        gaps = []
        for r in intervals:
            val = r.get("interval")
            if val is not None:
                try:
                    gaps.append(float(str(val).replace("+", "")))
                except (ValueError, TypeError):
                    pass
        close_pairs = sum(1 for g in gaps if 0 < g < 1.0)

    base_risk = 0.1 + len(recent_incidents) * 0.08 + close_pairs * 0.03
    risk = min(0.9, base_risk)

    return {
        "current_lap": current_lap,
        "recent_incidents": len(recent_incidents),
        "close_pairs_on_track": close_pairs,
        "incident_risk": round(float(risk), 4),
        "risk_level": _classify_risk(risk),
    }


def compute_weather_strategy_risk(weather_data: list[dict]) -> dict[str, Any]:
    """Assess weather-related strategy risk."""
    if not weather_data:
        return {"risk": "unknown", "recommendation": "monitor"}

    df = pd.DataFrame(weather_data)
    result: dict[str, Any] = {}

    if "rainfall" in df.columns:
        df["rainfall"] = pd.to_numeric(df["rainfall"], errors="coerce").fillna(0)
        current_rain = float(df["rainfall"].iloc[-1])
        rain_trend = float(df["rainfall"].diff().tail(5).mean())

        result["current_rainfall_mm"] = current_rain
        result["rain_trend"] = "increasing" if rain_trend > 0.1 else ("decreasing" if rain_trend < -0.1 else "stable")

        if current_rain > 2.0:
            result["tire_recommendation"] = "INTERMEDIATE_or_WET"
            result["risk_level"] = "high"
        elif current_rain > 0.5:
            result["tire_recommendation"] = "INTERMEDIATE"
            result["risk_level"] = "medium"
        else:
            result["tire_recommendation"] = "SLICK"
            result["risk_level"] = "low"

    if "track_temperature" in df.columns:
        df["track_temperature"] = pd.to_numeric(df["track_temperature"], errors="coerce")
        result["track_temp_c"] = round(float(df["track_temperature"].iloc[-1]), 1)

    return result


def _classify_risk(probability: float) -> str:
    if probability >= 0.7:
        return "high"
    elif probability >= 0.4:
        return "medium"
    return "low"
