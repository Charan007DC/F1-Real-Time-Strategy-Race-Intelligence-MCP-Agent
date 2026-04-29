"""Unit tests for guardrails."""
from __future__ import annotations

import pytest
from guardrails.hallucination_guard import check_for_hallucination, guard_llm_output
from guardrails.policy_constraints import validate_strategy_policy
from guardrails.confidence_thresholds import check_confidence, LowConfidenceError, enforce_confidence


class TestHallucinationGuard:
    def test_detects_placeholder_text(self):
        flags = check_for_hallucination("This is a placeholder response.")
        assert len(flags) > 0

    def test_detects_mock_data(self):
        flags = check_for_hallucination("Here is some mock data for you.")
        assert len(flags) > 0

    def test_clean_text_no_flags(self):
        flags = check_for_hallucination("Driver 1 completed lap 45 in 91.234 seconds.")
        assert len(flags) == 0

    def test_guard_penalises_confidence(self):
        output = {
            "summary": "This is a placeholder response with mock data.",
            "confidence": 0.9,
        }
        result = guard_llm_output(output, context="test")
        assert result["confidence"] < 0.9
        assert len(result["hallucination_flags"]) > 0

    def test_clean_output_unchanged_confidence(self):
        output = {
            "summary": "Driver completed the stint on medium compound tires.",
            "confidence": 0.85,
        }
        result = guard_llm_output(output, context="test")
        assert result["confidence"] == 0.85
        assert result["hallucination_flags"] == []


class TestPolicyConstraints:
    def test_single_compound_violation(self):
        strategy = {"compounds": ["MEDIUM", "MEDIUM"], "stop_laps": [30]}
        result = validate_strategy_policy(strategy)
        assert not result["policy_compliant"]
        assert len(result["policy_violations"]) > 0

    def test_valid_two_compound_strategy(self):
        strategy = {"compounds": ["SOFT", "HARD"], "stop_laps": [25]}
        result = validate_strategy_policy(strategy)
        assert result["policy_compliant"]

    def test_no_pit_stop_violation(self):
        strategy = {"compounds": ["MEDIUM"], "stop_laps": []}
        result = validate_strategy_policy(strategy)
        assert not result["policy_compliant"]

    def test_wet_race_no_pit_required(self):
        strategy = {"compounds": ["INTERMEDIATE", "WET"], "stop_laps": []}
        result = validate_strategy_policy(strategy)
        # Wet race: no mandatory pit stop
        assert result["policy_compliant"]


class TestConfidenceThresholds:
    def test_low_confidence_adds_warning(self):
        response = {"agent": "test_agent", "confidence": 0.3}
        check_confidence(response)
        assert "low_confidence_warning" in response

    def test_high_confidence_no_warning(self):
        response = {"agent": "test_agent", "confidence": 0.9}
        check_confidence(response)
        assert "low_confidence_warning" not in response

    def test_enforce_raises_on_low_confidence(self):
        response = {"confidence": 0.2}
        with pytest.raises(LowConfidenceError):
            enforce_confidence(response, "test_agent")

    def test_enforce_passes_high_confidence(self):
        response = {"confidence": 0.9}
        result = enforce_confidence(response, "test_agent")
        assert result["confidence"] == 0.9
