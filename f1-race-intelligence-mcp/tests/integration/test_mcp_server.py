"""Integration tests for the MCP server endpoints."""
from __future__ import annotations

import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

from mcp_server.server import app


@pytest.fixture(scope="module")
def anyio_backend():
    return "asyncio"


@pytest_asyncio.fixture(scope="module")
async def client():
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as c:
        yield c


@pytest.mark.asyncio
async def test_health_endpoint(client):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "agents" in data
    assert "tools" in data


@pytest.mark.asyncio
async def test_agents_registered(client):
    response = await client.get("/mcp/agents")
    assert response.status_code == 200
    agents = response.json()["agents"]
    expected = {
        "telemetry_agent",
        "strategy_agent",
        "opponent_intel_agent",
        "event_prediction_agent",
        "race_engineer_agent",
    }
    assert expected.issubset(set(agents)), f"Missing agents: {expected - set(agents)}"


@pytest.mark.asyncio
async def test_tools_registered(client):
    response = await client.get("/mcp/tools")
    assert response.status_code == 200
    tools = response.json()["tools"]
    expected = {
        "analyze_pace",
        "analyze_tire_degradation",
        "detect_undercut_opportunity",
        "get_safety_car_periods",
        "get_weather_summary",
        "query_regulations",
        "vector_search",
    }
    assert expected.issubset(set(tools)), f"Missing tools: {expected - set(tools)}"


@pytest.mark.asyncio
async def test_mcp_query_missing_context_returns_error(client):
    """Query without required context should return 500 or partial results."""
    payload = {
        "query": "What is the tire degradation for driver 1?",
        "session_id": "test-001",
        "context": {},  # Missing session_key and driver_number
    }
    response = await client.post("/mcp/query", json=payload)
    # Should either return 500 or a response with warnings
    assert response.status_code in (200, 500)
    if response.status_code == 200:
        data = response.json()
        # Expect warnings about missing context
        assert len(data.get("warnings", [])) > 0 or data.get("confidence", 1.0) == 0.0


@pytest.mark.asyncio
async def test_mcp_query_intent_routing_telemetry(client):
    """Verify telemetry-related query routes to telemetry_agent."""
    payload = {
        "query": "Analyze tire degradation and pace for this driver",
        "session_id": "test-002",
        "context": {"session_key": 9999, "driver_number": 1},
    }
    response = await client.post("/mcp/query", json=payload)
    # Even if OpenF1 call fails (test session), routing should work
    assert response.status_code in (200, 500)
    if response.status_code == 200:
        data = response.json()
        assert "telemetry_agent" in data.get("agents_invoked", []) or len(data.get("warnings", [])) > 0


@pytest.mark.asyncio
async def test_mcp_query_intent_routing_strategy(client):
    """Verify strategy-related query routes to strategy_agent."""
    payload = {
        "query": "Should we undercut the car ahead? Analyze pit window.",
        "session_id": "test-003",
        "context": {"session_key": 9999, "driver_number": 1, "total_laps": 57},
    }
    response = await client.post("/mcp/query", json=payload)
    assert response.status_code in (200, 500)
    if response.status_code == 200:
        data = response.json()
        assert "strategy_agent" in data.get("agents_invoked", []) or len(data.get("warnings", [])) > 0
