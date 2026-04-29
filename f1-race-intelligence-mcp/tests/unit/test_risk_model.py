"""Unit tests for event prediction risk model."""
from __future__ import annotations

import pytest
from agents.event_prediction_agent.risk_model import (
    compute_safety_car_probability,
    compute_incident_risk,
    compute_weather_strategy_risk,
    _classify_risk,
)


class TestSafetyCarProbability:
    def test_high_risk_circuit(self):
        result = compute_safety_car_probability(
            race_control_messages=[],
            weather_data=[],
            circuit="monaco",
            current_lap=1,
            total_laps=78,
        )
        assert result["sc_probability"] > 0.5
        assert result["circuit"] == "monaco"

    def test_incidents_increase_probability(self):
        no_incidents = compute_safety_car_probability(
            race_control_messages=[],
            weather_data=[],
            circuit="silverstone",
            current_lap=20,
            total_laps=52,
        )
        with_incidents = compute_safety_car_probability(
            race_control_messages=[
                {"message": "Incident between cars", "lap_number": 15},
                {"message": "Collision reported", "lap_number": 18},
            ],
            weather_data=[],
            circuit="silverstone",
            current_lap=20,
            total_laps=52,
        )
        assert with_incidents["sc_probability"] > no_incidents["sc_probability"]

    def test_rain_increases_probability(self):
        dry = compute_safety_car_probability(
            race_control_messages=[],
            weather_data=[{"rainfall": 0}],
            circuit="brazil",
            current_lap=10,
            total_laps=71,
        )
        wet = compute_safety_car_probability(
            race_control_messages=[],
            weather_data=[{"rainfall": 2.5}],
            circuit="brazil",
            current_lap=10,
            total_laps=71,
        )
        assert wet["sc_probability"] > dry["sc_probability"]

    def test_probability_bounded(self):
        result = compute_safety_car_probability(
            race_control_messages=[{"message": "incident"} for _ in range(20)],
            weather_data=[{"rainfall": 10}],
            circuit="monaco",
            current_lap=1,
            total_laps=78,
        )
        assert 0.0 <= result["sc_probability"] <= 1.0


class TestIncidentRisk:
    def test_close_cars_increase_risk(self):
        no_close = compute_incident_risk(
            race_control_messages=[],
            intervals=[{"interval": "+5.0"}, {"interval": "+8.0"}],
            current_lap=20,
        )
        close_cars = compute_incident_risk(
            race_control_messages=[],
            intervals=[{"interval": "+0.3"}, {"interval": "+0.5"}, {"interval": "+0.8"}],
            current_lap=20,
        )
        assert close_cars["incident_risk"] > no_close["incident_risk"]

    def test_risk_bounded(self):
        result = compute_incident_risk(
            race_control_messages=[{"message": "incident", "lap_number": 5} for _ in range(10)],
            intervals=[{"interval": "+0.1"} for _ in range(20)],
            current_lap=10,
        )
        assert 0.0 <= result["incident_risk"] <= 1.0


class TestWeatherStrategyRisk:
    def test_heavy_rain_recommends_wet_tires(self):
        result = compute_weather_strategy_risk([{"rainfall": 3.0, "track_temperature": 18}])
        assert "WET" in result.get("tire_recommendation", "") or "INTERMEDIATE" in result.get("tire_recommendation", "")

    def test_dry_recommends_slick(self):
        result = compute_weather_strategy_risk([{"rainfall": 0.0, "track_temperature": 35}])
        assert result.get("tire_recommendation") == "SLICK"

    def test_empty_weather_returns_unknown(self):
        result = compute_weather_strategy_risk([])
        assert result.get("risk") == "unknown"


class TestClassifyRisk:
    def test_high(self):
        assert _classify_risk(0.75) == "high"

    def test_medium(self):
        assert _classify_risk(0.5) == "medium"

    def test_low(self):
        assert _classify_risk(0.2) == "low"
