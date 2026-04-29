"""Unit tests for model_gateway provider resolution and JSON parsing."""
from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from model_gateway import _safe_parse, _groq_model, _together_model, _hf_model, ChatResponse


class TestSafeParse:
    def test_clean_json(self):
        result = _safe_parse('{"confidence": 0.8, "summary": "good"}')
        assert result["confidence"] == 0.8

    def test_json_in_markdown_fence(self):
        text = '```json\n{"confidence": 0.7}\n```'
        result = _safe_parse(text)
        assert result["confidence"] == 0.7

    def test_json_embedded_in_prose(self):
        text = 'Here is the analysis: {"confidence": 0.9, "summary": "fast"} end.'
        result = _safe_parse(text)
        assert result["confidence"] == 0.9

    def test_unparseable_returns_raw(self):
        result = _safe_parse("This is not JSON at all.")
        assert "raw_response" in result
        assert result["confidence"] == 0.0

    def test_empty_string(self):
        result = _safe_parse("")
        assert "raw_response" in result


class TestModelMapping:
    def test_groq_model_roles(self):
        # All roles should return a non-empty string
        for role in ["telemetry", "strategy", "opponent", "event", "engineer"]:
            model = _groq_model(role)
            assert isinstance(model, str) and len(model) > 0

    def test_together_model_roles(self):
        for role in ["telemetry", "strategy", "opponent", "event", "engineer"]:
            model = _together_model(role)
            assert isinstance(model, str) and "/" in model  # Together uses org/model format

    def test_hf_model_roles(self):
        for role in ["telemetry", "strategy", "opponent", "event", "engineer"]:
            model = _hf_model(role)
            assert isinstance(model, str) and "/" in model

    def test_unknown_role_returns_default(self):
        model = _groq_model("unknown_role")
        assert isinstance(model, str) and len(model) > 0


class TestProviderFailover:
    @pytest.mark.asyncio
    async def test_falls_back_to_together_when_groq_fails(self):
        """Gateway should try Together AI when Groq raises an error."""
        mock_together_response = ChatResponse(
            content='{"confidence": 0.8, "summary": "test"}',
            parsed={"confidence": 0.8, "summary": "test"},
            model_id="meta-llama/Meta-Llama-3.1-70B-Instruct-Turbo",
            provider="together",
            latency_s=1.2,
        )

        with (
            patch("model_gateway.settings") as mock_settings,
            patch("model_gateway._call_groq", side_effect=Exception("Groq unavailable")),
            patch("model_gateway._call_together", return_value=mock_together_response),
        ):
            mock_settings.groq_api_key = "test-groq-key"
            mock_settings.together_api_key = "test-together-key"
            mock_settings.huggingface_api_key = ""
            mock_settings.provider_priority = "groq,together,huggingface"
            mock_settings.max_reasoning_tokens = 512

            from model_gateway import chat
            result = await chat("strategy", [{"role": "user", "content": "test"}])

        assert result.provider == "together"
        assert result.parsed["confidence"] == 0.8

    @pytest.mark.asyncio
    async def test_raises_when_all_providers_fail(self):
        """RuntimeError raised when every provider fails."""
        with (
            patch("model_gateway.settings") as mock_settings,
            patch("model_gateway._call_groq", side_effect=Exception("Groq down")),
            patch("model_gateway._call_together", side_effect=Exception("Together down")),
        ):
            mock_settings.groq_api_key = "key1"
            mock_settings.together_api_key = "key2"
            mock_settings.huggingface_api_key = ""
            mock_settings.provider_priority = "groq,together,huggingface"
            mock_settings.max_reasoning_tokens = 512

            from model_gateway import chat
            with pytest.raises(RuntimeError, match="All LLM providers failed"):
                await chat("event", [{"role": "user", "content": "test"}])

    @pytest.mark.asyncio
    async def test_skips_providers_without_keys(self):
        """Providers with no API key should be silently skipped."""
        mock_groq_response = ChatResponse(
            content='{"confidence": 0.9}',
            parsed={"confidence": 0.9},
            model_id="llama-3.1-70b-versatile",
            provider="groq",
            latency_s=0.5,
        )

        with (
            patch("model_gateway.settings") as mock_settings,
            patch("model_gateway._call_groq", return_value=mock_groq_response),
        ):
            mock_settings.groq_api_key = "valid-key"
            mock_settings.together_api_key = ""   # no key — should be skipped
            mock_settings.huggingface_api_key = ""
            mock_settings.provider_priority = "groq,together,huggingface"
            mock_settings.max_reasoning_tokens = 512

            from model_gateway import chat
            result = await chat("telemetry", [{"role": "user", "content": "test"}])

        assert result.provider == "groq"
