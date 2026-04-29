"""Pydantic schemas for validating agent and tool outputs."""
from __future__ import annotations

from typing import Any
from pydantic import BaseModel, Field, field_validator


class LapAnalysisSchema(BaseModel):
    driver_number: int
    session_key: int
    lap_count: int = Field(ge=0)
    best_lap_s: float = Field(gt=0, lt=300)
    mean_lap_s: float = Field(gt=0, lt=300)
    std_lap_s: float = Field(ge=0)
    pace_trend: str
    sector_analysis: dict = Field(default_factory=dict)


class TireDegradationSchema(BaseModel):
    driver_number: int
    session_key: int
    stints: list[dict]


class StrategyReasoningSchema(BaseModel):
    summary: str = Field(min_length=10)
    recommended_strategy: str | None = None
    key_risks: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)

    @field_validator("confidence")
    @classmethod
    def confidence_range(cls, v: float) -> float:
        return max(0.0, min(1.0, v))


class ThreatScoreSchema(BaseModel):
    driver_number: int
    threat_score: float = Field(ge=0.0, le=1.0)
    threat_level: str
    pit_probability: float = Field(ge=0.0, le=1.0)


class RaceCommandSchema(BaseModel):
    command: str = Field(min_length=5)
    rationale: str = Field(min_length=10)
    urgency: str
    confidence: float = Field(ge=0.0, le=1.0)

    @field_validator("urgency")
    @classmethod
    def valid_urgency(cls, v: str) -> str:
        allowed = {"low", "medium", "high", "critical"}
        if v.lower() not in allowed:
            return "medium"
        return v.lower()


class WeatherSummarySchema(BaseModel):
    session_key: int
    data_points: int = Field(ge=0)
    rain_detected: bool = False
    wet_conditions: bool = False


SCHEMA_MAP: dict[str, type[BaseModel]] = {
    "analyze_pace": LapAnalysisSchema,
    "analyze_tire_degradation": TireDegradationSchema,
    "get_weather_summary": WeatherSummarySchema,
}
