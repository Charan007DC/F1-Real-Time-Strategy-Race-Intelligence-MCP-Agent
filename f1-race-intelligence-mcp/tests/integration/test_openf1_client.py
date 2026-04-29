"""Integration tests for OpenF1 client against live API."""
from __future__ import annotations

import pytest
import pytest_asyncio

from tools.openf1_client import (
    get_sessions,
    get_laps,
    get_stints,
    get_weather,
    get_race_control,
    get_latest_session_key,
)


@pytest.mark.asyncio
async def test_get_sessions_2023():
    """Verify we can fetch sessions for 2023 season."""
    sessions = await get_sessions(year=2023)
    assert isinstance(sessions, list)
    assert len(sessions) > 0
    # Each session should have a session_key
    for s in sessions[:5]:
        assert "session_key" in s


@pytest.mark.asyncio
async def test_get_singapore_2023_session_key():
    """Verify Singapore 2023 race session key is resolvable."""
    # Singapore 2023 is round 15
    try:
        session_key = await get_latest_session_key(year=2023, round_number=15, session_type="Race")
        assert isinstance(session_key, int)
        assert session_key > 0
    except ValueError as e:
        pytest.skip(f"Session not found: {e}")


@pytest.mark.asyncio
async def test_get_laps_returns_list():
    """Verify laps endpoint returns a list for a known session."""
    sessions = await get_sessions(year=2023)
    if not sessions:
        pytest.skip("No sessions available")

    # Find a race session
    race_sessions = [s for s in sessions if s.get("session_type", "").lower() == "race"]
    if not race_sessions:
        pytest.skip("No race sessions found")

    session_key = int(race_sessions[0]["session_key"])
    laps = await get_laps(session_key)
    assert isinstance(laps, list)


@pytest.mark.asyncio
async def test_get_weather_returns_list():
    """Verify weather endpoint returns data."""
    sessions = await get_sessions(year=2023)
    if not sessions:
        pytest.skip("No sessions available")

    race_sessions = [s for s in sessions if s.get("session_type", "").lower() == "race"]
    if not race_sessions:
        pytest.skip("No race sessions found")

    session_key = int(race_sessions[0]["session_key"])
    weather = await get_weather(session_key)
    assert isinstance(weather, list)
    if weather:
        # Verify expected fields
        first = weather[0]
        assert any(k in first for k in ["air_temperature", "track_temperature", "rainfall"])


@pytest.mark.asyncio
async def test_get_race_control_returns_list():
    """Verify race control endpoint returns messages."""
    sessions = await get_sessions(year=2023)
    if not sessions:
        pytest.skip("No sessions available")

    race_sessions = [s for s in sessions if s.get("session_type", "").lower() == "race"]
    if not race_sessions:
        pytest.skip("No race sessions found")

    session_key = int(race_sessions[0]["session_key"])
    messages = await get_race_control(session_key)
    assert isinstance(messages, list)
