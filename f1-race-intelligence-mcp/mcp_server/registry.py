"""Agent and tool registry for MCP routing."""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine

logger = logging.getLogger(__name__)


@dataclass
class AgentDescriptor:
    name: str
    description: str
    intents: list[str]
    handler: Callable[..., Coroutine[Any, Any, dict]]
    tools: list[str] = field(default_factory=list)


@dataclass
class ToolDescriptor:
    name: str
    description: str
    handler: Callable[..., Coroutine[Any, Any, Any]]
    schema: dict = field(default_factory=dict)


class AgentRegistry:
    """Central registry for all agents and tools."""

    def __init__(self) -> None:
        self._agents: dict[str, AgentDescriptor] = {}
        self._tools: dict[str, ToolDescriptor] = {}

    def register_agent(self, descriptor: AgentDescriptor) -> None:
        self._agents[descriptor.name] = descriptor
        logger.info("Registered agent: %s", descriptor.name)

    def register_tool(self, descriptor: ToolDescriptor) -> None:
        self._tools[descriptor.name] = descriptor
        logger.info("Registered tool: %s", descriptor.name)

    def get_agent(self, name: str) -> AgentDescriptor | None:
        return self._agents.get(name)

    def get_tool(self, name: str) -> ToolDescriptor | None:
        return self._tools.get(name)

    def list_agents(self) -> list[str]:
        return list(self._agents.keys())

    def list_tools(self) -> list[str]:
        return list(self._tools.keys())

    def resolve_agents_for_intent(self, intent: str) -> list[AgentDescriptor]:
        """Return agents whose intent list contains the given intent keyword."""
        matched = []
        intent_lower = intent.lower()
        for agent in self._agents.values():
            if any(kw in intent_lower for kw in agent.intents):
                matched.append(agent)
        if not matched:
            # fallback: race_engineer handles general queries
            fallback = self._agents.get("race_engineer_agent")
            if fallback:
                matched.append(fallback)
        return matched


# Singleton
registry = AgentRegistry()
