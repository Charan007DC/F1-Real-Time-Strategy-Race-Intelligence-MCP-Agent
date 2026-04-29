"""Unit tests for telemetry tools using real FastF1 replay data."""
from __future__ import annotations

import pytest
import fastf1
import pandas as pd
import numpy as np

from mcp_server.config import settings as _cfg
from tools.telemetry_tools import (
    _compute_pace_trend,
    _classify_degradation,
    _sector_analysis,
)

# Enable local FastF1 cache once at module level
fastf1.Cache.enable_cache(_cfg.fastf1_cache_dir)


@pytest.fixture(scope="module")
def singapore_2023_laps():
    """Load 2023 Singapore GP lap data via FastF1 (cached locally)."""
    session = fastf1.get_session(2023, "Singapore", "R")
    session.load(laps=True, telemetry=False, weather=False, messages=False)
    return session.laps


class TestPaceTrend:
    def test_improving_trend(self):
        times = [92.0, 91.5, 91.0, 90.8, 90.5]
        assert _compute_pace_trend(times) == "improving"

    def test_degrading_trend(self):
        times = [90.0, 90.5, 91.0, 91.8, 92.5]
        assert _compute_pace_trend(times) == "degrading"

    def test_stable_trend(self):
        times = [91.0, 91.1, 90.9, 91.0, 91.05]
        assert _compute_pace_trend(times) == "stable"

    def test_insufficient_data(self):
        assert _compute_pace_trend([91.0]) == "insufficient_data"
        assert _compute_pace_trend([]) == "insufficient_data"


class TestDegradationClassification:
    def test_low_degradation(self):
        assert _classify_degradation(0.03) == "low"

    def test_medium_degradation(self):
        assert _classify_degradation(0.10) == "medium"

    def test_high_degradation(self):
        assert _classify_degradation(0.20) == "high"


class TestSectorAnalysis:
    def test_sector_analysis_with_real_data(self, singapore_2023_laps):
        """Test sector analysis using real FastF1 data."""
        driver_laps = singapore_2023_laps.pick_driver("VER")
        if driver_laps.empty:
            pytest.skip("No VER laps in Singapore 2023")

        df = driver_laps[["Sector1Time", "Sector2Time", "Sector3Time"]].copy()
        df = df.rename(columns={
            "Sector1Time": "duration_sector_1",
            "Sector2Time": "duration_sector_2",
            "Sector3Time": "duration_sector_3",
        })
        for col in ["duration_sector_1", "duration_sector_2", "duration_sector_3"]:
            df[col] = df[col].dt.total_seconds()

        result = _sector_analysis(df)
        assert isinstance(result, dict)
        assert len(result) > 0
        for sector_data in result.values():
            assert "best" in sector_data
            assert sector_data["best"] > 0
            assert sector_data["best"] < 120


class TestRealLapData:
    def test_lap_times_are_realistic(self, singapore_2023_laps):
        """Verify FastF1 lap times are in realistic F1 range."""
        valid_laps = singapore_2023_laps.dropna(subset=["LapTime"])
        lap_seconds = valid_laps["LapTime"].dt.total_seconds()
        assert (lap_seconds > 90).all(), "Some lap times unrealistically fast"
        assert (lap_seconds < 200).all(), "Some lap times unrealistically slow"
