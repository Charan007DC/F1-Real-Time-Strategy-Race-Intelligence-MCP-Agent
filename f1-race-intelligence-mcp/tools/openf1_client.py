"""Async OpenF1 API client with retry logic and rate limiting."""
from __future__ import annotations

import logging
from typing import Any

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from mcp_server.config import settings

logger = logging.getLogger(__name__)

_client: httpx.AsyncClient | None = None


def get_client() -> httpx.AsyncClient:
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            base_url=settings.openf1_base_url,
            timeout=settings.openf1_timeout,
            headers={"Accept": "application/json"},
        )
    return _client


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError)),
)
async def openf1_get(endpoint: str, params: dict[str, Any] | None = None) -> list[dict]:
    """
    Perform a GET request against the OpenF1 API.
    Returns parsed JSON list. Raises on non-2xx.
    """
    client = get_client()
    logger.debug("OpenF1 GET %s params=%s", endpoint, params)
    response = await client.get(endpoint, params=params or {})
    response.raise_for_status()
    data = response.json()
    if not isinstance(data, list):
        raise ValueError(f"Unexpected OpenF1 response shape for {endpoint}: {type(data)}")
    logger.debug("OpenF1 %s returned %d records", endpoint, len(data))
    return data


async def get_car_data(session_key: int, driver_number: int) -> list[dict]:
    return await openf1_get("/car_data", {"session_key": session_key, "driver_number": driver_number})


async def get_laps(session_key: int, driver_number: int | None = None) -> list[dict]:
    params: dict[str, Any] = {"session_key": session_key}
    if driver_number is not None:
        params["driver_number"] = driver_number
    return await openf1_get("/laps", params)


async def get_location(session_key: int, driver_number: int) -> list[dict]:
    return await openf1_get("/location", {"session_key": session_key, "driver_number": driver_number})


async def get_stints(session_key: int, driver_number: int | None = None) -> list[dict]:
    params: dict[str, Any] = {"session_key": session_key}
    if driver_number is not None:
        params["driver_number"] = driver_number
    return await openf1_get("/stints", params)


async def get_pit(session_key: int, driver_number: int | None = None) -> list[dict]:
    params: dict[str, Any] = {"session_key": session_key}
    if driver_number is not None:
        params["driver_number"] = driver_number
    return await openf1_get("/pit", params)


async def get_intervals(session_key: int) -> list[dict]:
    return await openf1_get("/intervals", {"session_key": session_key})


async def get_position(session_key: int) -> list[dict]:
    return await openf1_get("/position", {"session_key": session_key})


async def get_overtakes(session_key: int) -> list[dict]:
    return await openf1_get("/overtakes", {"session_key": session_key})


async def get_race_control(session_key: int) -> list[dict]:
    return await openf1_get("/race_control", {"session_key": session_key})


async def get_weather(session_key: int) -> list[dict]:
    return await openf1_get("/weather", {"session_key": session_key})


async def get_championship_drivers(year: int) -> list[dict]:
    return await openf1_get("/drivers", {"year": year})


async def get_championship_teams(year: int) -> list[dict]:
    return await openf1_get("/teams", {"year": year})


async def get_sessions(year: int, round_number: int | None = None) -> list[dict]:
    params: dict[str, Any] = {"year": year}
    if round_number is not None:
        params["round_number"] = round_number
    return await openf1_get("/sessions", params)


async def get_latest_session_key(year: int, round_number: int, session_type: str = "Race") -> int:
    """Resolve the session_key for a given year/round/type."""
    sessions = await get_sessions(year, round_number)
    for s in sessions:
        if s.get("session_type", "").lower() == session_type.lower():
            return int(s["session_key"])
    raise ValueError(f"No {session_type} session found for year={year} round={round_number}")
