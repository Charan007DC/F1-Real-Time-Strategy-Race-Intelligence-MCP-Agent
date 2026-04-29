"""Unit tests for opponent threat model."""
from __future__ import annotations

import pytest
from agents.opponent_intel_agent.threat_model import (
    compute_threat_score,
    _classify_threat,
    _pit_probability,
    _position_trend,
)


MOCK_INTERVALS = [
    {"driver_number": 44, "gap_to_leader": "+5.2", "interval": "+1.1"},
    {"driver_number": 44, "gap_to_leader": "+4.8", "interval": "+0.9"},
    {"driver_number": 44, "gap_to_leader": "+4.3", "interval": "+0.7"},
    {"driver_number": 1, "gap_to_leader": "+0.0", "interval": "+0.0"},
]

MOCK_STINTS = [
    {"stint_number": 2, "compound": "SOFT", "lap_start": 20, "lap_end": None}
]

MOCK_POSITIONS = [
    {"driver_number": 44, "position": 3},
    {"driver_number": 44, "position": 3},
    {"driver_number": 44, "position": 2},
    {"driver_number": 44, "position": 2},
]


class TestThreatScore:
    def test_returns_valid_score(self):
        result = compute_threat_score(
            driver_number=44,
            intervals=MOCK_INTERVALS,
            stints=MOCK_STINTS,
            pit_history=[],
            positions=MOCK_POSITIONS,
        )
        assert 0.0 <= result["threat_score"] <= 1.0
        assert result["threat_level"] in {"low", "medium", "high", "critical"}

    def test_threat_level_classification(self):
        assert _classify_threat(0.8) == "critical"
        assert _classify_threat(0.6) == "high"
        assert _classify_threat(0.4) == "medium"
        assert _classify_threat(0.2) == "low"

    def test_high_tire_age_increases_threat(self):
        old_stints = [{"stint_number": 1, "compound": "SOFT", "lap_start": 1, "lap_end": 28}]
        new_stints = [{"stint_number": 1, "compound": "SOFT", "lap_start": 1, "lap_end": 5}]

        old_result = compute_threat_score(44, MOCK_INTERVALS, old_stints, [], MOCK_POSITIONS)
        new_result = compute_threat_score(44, MOCK_INTERVALS, new_stints, [], MOCK_POSITIONS)

        assert old_result["threat_score"] >= new_result["threat_score"]


class TestPitProbability:
    def test_old_soft_tires_high_probability(self):
        stints = [{"stint_number": 1, "compound": "SOFT", "lap_start": 1, "lap_end": 18}]
        prob = _pit_probability(stints, [])
        assert prob > 0.7, f"Expected high pit probability for old softs, got {prob}"

    def test_fresh_hard_tires_low_probability(self):
        stints = [{"stint_number": 2, "compound": "HARD", "lap_start": 25, "lap_end": 30}]
        prob = _pit_probability(stints, [])
        assert prob < 0.3, f"Expected low pit probability for fresh hards, got {prob}"


class TestPositionTrend:
    def test_gaining_positions(self):
        positions = [
            {"driver_number": 44, "position": 5},
            {"driver_number": 44, "position": 4},
            {"driver_number": 44, "position": 3},
            {"driver_number": 44, "position": 2},
        ]
        result = _position_trend(44, positions)
        assert result["trend"] == "gaining"

    def test_losing_positions(self):
        positions = [
            {"driver_number": 44, "position": 2},
            {"driver_number": 44, "position": 3},
            {"driver_number": 44, "position": 4},
            {"driver_number": 44, "position": 5},
        ]
        result = _position_trend(44, positions)
        assert result["trend"] == "losing"
