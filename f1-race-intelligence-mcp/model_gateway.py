"""
model_gateway.py — Unified LLM provider abstraction with failover.

Provider priority (configurable via PROVIDER_PRIORITY env var):
  1. Groq       — primary, fastest inference, free tier available
  2. Together AI — fallback, broad open-model catalogue
  3. HuggingFace — optional secondary fallback via Inference API

Each agent passes its logical model name (e.g. "telemetry") and the gateway
resolves the correct provider + model ID, handles retries, and fails over
automatically when a provider is unavailable or rate-limited.

All responses are normalised to a common ChatResponse dataclass so agents
never need to know which provider served the request.
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass
from typing import Any

import httpx
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
    before_sleep_log,
)

from mcp_server.config import settings

logger = logging.getLogger(__name__)

# ── Response type ─────────────────────────────────────────────────────────────

@dataclass
class ChatResponse:
    content: str          # raw text from the model
    parsed: dict          # JSON-parsed content (best-effort)
    model_id: str         # actual model that served the request
    provider: str         # "groq" | "together" | "huggingface"
    latency_s: float


# ── Provider base URLs ────────────────────────────────────────────────────────

GROQ_BASE = "https://api.groq.com/openai/v1"
TOGETHER_BASE = "https://api.together.xyz/v1"
HF_BASE = "https://api-inference.huggingface.co/models"

# ── Agent → model mapping per provider ───────────────────────────────────────

def _groq_model(agent_role: str) -> str:
    """Return the Groq model ID for a given agent role."""
    mapping = {
        "telemetry": settings.telemetry_model.split("::")[-1],
        "strategy":  settings.strategy_model.split("::")[-1],
        "opponent":  settings.opponent_model.split("::")[-1],
        "event":     settings.event_model.split("::")[-1],
        "engineer":  settings.engineer_model.split("::")[-1],
    }
    return mapping.get(agent_role, "llama-3.1-70b-versatile")


def _together_model(agent_role: str) -> str:
    mapping = {
        "telemetry": settings.together_telemetry_model,
        "strategy":  settings.together_strategy_model,
        "opponent":  settings.together_opponent_model,
        "event":     settings.together_event_model,
        "engineer":  settings.together_engineer_model,
    }
    return mapping.get(agent_role, "meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo")


def _hf_model(agent_role: str) -> str:
    mapping = {
        "telemetry": settings.hf_telemetry_model,
        "strategy":  settings.hf_strategy_model,
        "opponent":  settings.hf_opponent_model,
        "event":     settings.hf_event_model,
        "engineer":  settings.hf_engineer_model,
    }
    return mapping.get(agent_role, "meta-llama/Llama-3.1-8B-Instruct")


# ── Provider implementations ──────────────────────────────────────────────────

async def _call_groq(
    agent_role: str,
    messages: list[dict],
    temperature: float,
    max_tokens: int,
) -> ChatResponse:
    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY not set")

    model_id = _groq_model(agent_role)
    t0 = time.perf_counter()

    async with httpx.AsyncClient(timeout=60) as client:
        resp = await client.post(
            f"{GROQ_BASE}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.groq_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_id,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()

    latency = time.perf_counter() - t0
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    return ChatResponse(
        content=content,
        parsed=_safe_parse(content),
        model_id=model_id,
        provider="groq",
        latency_s=round(latency, 3),
    )


async def _call_together(
    agent_role: str,
    messages: list[dict],
    temperature: float,
    max_tokens: int,
) -> ChatResponse:
    if not settings.together_api_key:
        raise ValueError("TOGETHER_API_KEY not set")

    model_id = _together_model(agent_role)
    t0 = time.perf_counter()

    async with httpx.AsyncClient(timeout=90) as client:
        resp = await client.post(
            f"{TOGETHER_BASE}/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.together_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_id,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
                "response_format": {"type": "json_object"},
            },
        )
        resp.raise_for_status()

    latency = time.perf_counter() - t0
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    return ChatResponse(
        content=content,
        parsed=_safe_parse(content),
        model_id=model_id,
        provider="together",
        latency_s=round(latency, 3),
    )


async def _call_huggingface(
    agent_role: str,
    messages: list[dict],
    temperature: float,
    max_tokens: int,
) -> ChatResponse:
    """
    HuggingFace Inference API — uses the chat-completion compatible endpoint
    available for supported models.
    """
    if not settings.huggingface_api_key:
        raise ValueError("HUGGINGFACE_API_KEY not set")

    model_id = _hf_model(agent_role)
    t0 = time.perf_counter()

    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"https://api-inference.huggingface.co/models/{model_id}/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {settings.huggingface_api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_id,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
        )
        resp.raise_for_status()

    latency = time.perf_counter() - t0
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    return ChatResponse(
        content=content,
        parsed=_safe_parse(content),
        model_id=model_id,
        provider="huggingface",
        latency_s=round(latency, 3),
    )


# ── Provider dispatch table ───────────────────────────────────────────────────

_PROVIDERS: dict[str, Any] = {
    "groq": _call_groq,
    "together": _call_together,
    "huggingface": _call_huggingface,
}


# ── Public interface ──────────────────────────────────────────────────────────

async def chat(
    agent_role: str,
    messages: list[dict[str, str]],
    temperature: float = 0.1,
    max_tokens: int | None = None,
) -> ChatResponse:
    """
    Send a chat request through the provider chain with automatic failover.

    Args:
        agent_role: one of "telemetry" | "strategy" | "opponent" | "event" | "engineer"
        messages:   OpenAI-format message list [{"role": ..., "content": ...}]
        temperature: sampling temperature (default 0.1 for deterministic F1 analysis)
        max_tokens:  token limit (defaults to settings.max_reasoning_tokens)

    Returns:
        ChatResponse with .parsed dict and .provider metadata

    Raises:
        RuntimeError if all configured providers fail
    """
    tokens = max_tokens or settings.max_reasoning_tokens
    priority = [p.strip() for p in settings.provider_priority.split(",")]
    errors: list[str] = []

    for provider_name in priority:
        fn = _PROVIDERS.get(provider_name)
        if fn is None:
            logger.warning("Unknown provider '%s' in PROVIDER_PRIORITY", provider_name)
            continue

        # Skip providers with no API key configured
        key_attr = f"{provider_name}_api_key"
        if not getattr(settings, key_attr, ""):
            logger.debug("Skipping %s — no API key configured", provider_name)
            continue

        try:
            logger.debug("Calling %s for agent_role=%s", provider_name, agent_role)
            response = await _call_with_retry(fn, agent_role, messages, temperature, tokens)
            logger.info(
                "LLM response: provider=%s model=%s latency=%.2fs",
                response.provider,
                response.model_id,
                response.latency_s,
            )
            return response

        except Exception as exc:
            msg = f"{provider_name}: {exc}"
            errors.append(msg)
            logger.warning("Provider %s failed, trying next: %s", provider_name, exc)

    raise RuntimeError(
        f"All LLM providers failed for agent_role='{agent_role}'. "
        f"Errors: {'; '.join(errors)}. "
        "Check API keys in .env (GROQ_API_KEY, TOGETHER_API_KEY, HUGGINGFACE_API_KEY)."
    )


@retry(
    stop=stop_after_attempt(2),
    wait=wait_exponential(multiplier=1, min=2, max=8),
    retry=retry_if_exception_type(httpx.HTTPStatusError),
    before_sleep=before_sleep_log(logger, logging.WARNING),
    reraise=True,
)
async def _call_with_retry(fn, agent_role, messages, temperature, max_tokens) -> ChatResponse:
    """Wrap a provider call with retry on transient HTTP errors (429, 5xx)."""
    try:
        return await fn(agent_role, messages, temperature, max_tokens)
    except httpx.HTTPStatusError as exc:
        # Only retry on rate-limit (429) or server errors (5xx)
        if exc.response.status_code in (429, 500, 502, 503, 504):
            raise  # tenacity will retry
        raise  # other 4xx — re-raise immediately


# ── Helpers ───────────────────────────────────────────────────────────────────

def _safe_parse(content: str) -> dict:
    """
    Best-effort JSON parse. Extracts the first JSON object from the content
    even if the model wraps it in markdown code fences.
    """
    text = content.strip()

    # Strip markdown fences
    if text.startswith("```"):
        lines = text.splitlines()
        text = "\n".join(
            l for l in lines if not l.startswith("```")
        ).strip()

    # Try direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    # Find first {...} block
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        try:
            return json.loads(text[start : end + 1])
        except json.JSONDecodeError:
            pass

    logger.warning("Could not parse JSON from model response; returning raw text")
    return {"raw_response": content, "confidence": 0.0}
