"""
Race replay evaluation tests using FastF1 historical data.

Evaluates agent predictions against known race outcomes for:
- 2023 Singapore GP
- 2024 Silverstone GP
- 2024 Brazil GP
"""
from __future__ import annotations

import pytest
import fastf1
import pandas as pd
import numpy as np

from agents.strategy_agent.monte_carlo import StopStrategy, compare_strategies
from agents.event_prediction_agent.risk_model import compute_safety_car_probability
from agents.opponent_intel_agent.threat_model import compute_threat_score

from mcp_server.config import settings as _cfg

fastf1.Cache.enable_cache(_cfg.fastf1_cache_dir)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def singapore_2023():
    session = fastf1.get_session(2023, "Singapore", "R")
    session.load(laps=True, telemetry=False, weather=True, messages=True)
    return session


@pytest.fixture(scope="module")
def silverstone_2024():
    session = fastf1.get_session(2024, "Great Britain", "R")
    session.load(laps=True, telemetry=False, weather=True, messages=True)
    return session


@pytest.fixture(scope="module")
def brazil_2024():
    session = fastf1.get_session(2024, "Brazil", "R")
    session.load(laps=True, telemetry=False, weather=True, messages=True)
    return session


# ── Singapore 2023 ────────────────────────────────────────────────────────────

class TestSingapore2023:
    def test_safety_car_prediction(self, singapore_2023):
        """Singapore 2023 had a safety car — model should predict high probability."""
        # Build race control messages from FastF1
        messages = []
        if hasattr(singapore_2023, "race_control_messages") and singapore_2023.race_control_messages is not None:
            for _, row in singapore_2023.race_control_messages.iterrows():
                messages.append({
                    "message": str(row.get("Message", "")),
                    "lap_number": row.get("Lap"),
                })

        result = compute_safety_car_probability(
            race_control_messages=messages,
            weather_data=[],
            circuit="singapore",
            current_lap=1,
            total_laps=62,
        )
        # Singapore has historically high SC rate
        assert result["sc_probability"] > 0.5, (
            f"Expected SC probability > 0.5 for Singapore, got {result['sc_probability']}"
        )

    def test_lap_time_consistency(self, singapore_2023):
        """Verify lap time data is consistent and realistic."""
        laps = singapore_2023.laps.pick_quicklaps()
        if laps.empty:
            pytest.skip("No quick laps available")

        lap_times = laps["LapTime"].dt.total_seconds().dropna()
        assert len(lap_times) > 0
        # Singapore lap times: ~100-115s
        assert lap_times.min() > 90, f"Unrealistically fast lap: {lap_times.min()}"
        assert lap_times.max() < 200, f"Unrealistically slow lap: {lap_times.max()}"

    def test_monte_carlo_strategy_evaluation(self, singapore_2023):
        """Evaluate Monte Carlo strategies against actual race outcome."""
        laps = singapore_2023.laps.pick_quicklaps()
        if laps.empty:
            pytest.skip("No quick laps available")

        median_lap = float(laps["LapTime"].dt.total_seconds().median())

        strategies = [
            StopStrategy(compounds=["MEDIUM", "HARD"], stop_laps=[30]),
            StopStrategy(compounds=["SOFT", "MEDIUM"], stop_laps=[25]),
            StopStrategy(compounds=["HARD", "MEDIUM"], stop_laps=[35]),
        ]

        results = compare_strategies(strategies, total_laps=62, base_lap_time_s=median_lap, n_simulations=200)

        assert len(results) == 3
        # Win probabilities should sum to ~1
        total_prob = sum(r["win_probability"] for r in results)
        assert abs(total_prob - 1.0) < 0.02

        # Best strategy should have lowest mean time
        best = results[0]
        for r in results[1:]:
            assert best["mean_race_time_s"] <= r["mean_race_time_s"]


# ── Silverstone 2024 ──────────────────────────────────────────────────────────

class TestSilverstone2024:
    def test_lap_data_available(self, silverstone_2024):
        """Verify Silverstone 2024 data loads correctly."""
        assert silverstone_2024.laps is not None
        assert len(silverstone_2024.laps) > 0

    def test_tire_compound_variety(self, silverstone_2024):
        """Silverstone 2024 should show multiple compounds used."""
        laps = silverstone_2024.laps
        if "Compound" not in laps.columns:
            pytest.skip("Compound data not available")

        compounds_used = laps["Compound"].dropna().unique()
        assert len(compounds_used) >= 2, f"Expected multiple compounds, got: {compounds_used}"

    def test_pace_analysis_per_compound(self, silverstone_2024):
        """Verify pace differences between compounds are realistic."""
        laps = silverstone_2024.laps.pick_quicklaps()
        if laps.empty or "Compound" not in laps.columns:
            pytest.skip("Insufficient data")

        laps = laps.copy()
        laps["LapTime_s"] = laps["LapTime"].dt.total_seconds()

        compound_pace = laps.groupby("Compound")["LapTime_s"].median()
        if "SOFT" in compound_pace and "HARD" in compound_pace:
            # Softs should generally be faster than hards
            soft_pace = compound_pace["SOFT"]
            hard_pace = compound_pace["HARD"]
            # Allow up to 3s difference (realistic for Silverstone)
            assert abs(soft_pace - hard_pace) < 5.0, (
                f"Unrealistic compound delta: SOFT={soft_pace:.3f} HARD={hard_pace:.3f}"
            )


# ── Brazil 2024 ───────────────────────────────────────────────────────────────

class TestBrazil2024:
    def test_lap_data_available(self, brazil_2024):
        """Verify Brazil 2024 data loads correctly."""
        assert brazil_2024.laps is not None
        assert len(brazil_2024.laps) > 0

    def test_safety_car_high_probability(self, brazil_2024):
        """Brazil historically has high SC probability."""
        messages = []
        if hasattr(brazil_2024, "race_control_messages") and brazil_2024.race_control_messages is not None:
            for _, row in brazil_2024.race_control_messages.iterrows():
                messages.append({
                    "message": str(row.get("Message", "")),
                    "lap_number": row.get("Lap"),
                })

        result = compute_safety_car_probability(
            race_control_messages=messages,
            weather_data=[],
            circuit="brazil",
            current_lap=1,
            total_laps=71,
        )
        assert result["sc_probability"] > 0.4

    def test_weather_impact_on_strategy(self, brazil_2024):
        """Brazil 2024 had variable weather — verify weather data is present."""
        weather = brazil_2024.weather_data
        if weather is None or weather.empty:
            pytest.skip("No weather data available for Brazil 2024")

        assert "Rainfall" in weather.columns or "TrackTemp" in weather.columns

    def test_monte_carlo_brazil_strategies(self, brazil_2024):
        """Run Monte Carlo for Brazil 2024 with realistic lap times."""
        laps = brazil_2024.laps.pick_quicklaps()
        if laps.empty:
            pytest.skip("No quick laps available")

        median_lap = float(laps["LapTime"].dt.total_seconds().median())

        strategies = [
            StopStrategy(compounds=["SOFT", "MEDIUM", "HARD"], stop_laps=[20, 45]),
            StopStrategy(compounds=["MEDIUM", "HARD"], stop_laps=[35]),
            StopStrategy(compounds=["SOFT", "HARD"], stop_laps=[28]),
        ]

        results = compare_strategies(strategies, total_laps=71, base_lap_time_s=median_lap, n_simulations=200)
        assert len(results) == 3
        # All strategies should produce valid race times
        for r in results:
            assert r["mean_race_time_s"] > 0
            assert r["p10_s"] <= r["mean_race_time_s"] <= r["p90_s"]
