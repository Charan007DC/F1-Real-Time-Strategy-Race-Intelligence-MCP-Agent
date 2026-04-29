"""Hallucination detection for LLM outputs."""
from __future__ import annotations

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

# Patterns that indicate fabricated/hallucinated content
HALLUCINATION_PATTERNS = [
    r"\bI don't have access\b",
    r"\bI cannot access real-time\b",
    r"\bas of my knowledge cutoff\b",
    r"\bI'm unable to provide real\b",
    r"\bsample data\b",
    r"\bexample output\b",
    r"\bplaceholder\b",
    r"\bfake\b",
    r"\bmock\b",
    r"\bN/A\b",
    r"\bTBD\b",
    r"\bLorem ipsum\b",
]

# Numeric sanity bounds for F1 data
NUMERIC_BOUNDS: dict[str, tuple[float, float]] = {
    "lap_time_s": (60.0, 200.0),
    "speed_kmh": (0.0, 380.0),
    "tire_age_laps": (0.0, 60.0),
    "gap_s": (0.0, 300.0),
    "confidence": (0.0, 1.0),
    "threat_score": (0.0, 1.0),
    "pit_duration_s": (1.5, 60.0),
}


def check_for_hallucination(text: str) -> list[str]:
    """Return list of hallucination pattern matches found in text."""
    found = []
    for pattern in HALLUCINATION_PATTERNS:
        if re.search(pattern, text, re.IGNORECASE):
            found.append(pattern)
    return found


def validate_numeric_field(field_name: str, value: Any) -> bool:
    """Check if a numeric value is within expected F1 bounds."""
    bounds = NUMERIC_BOUNDS.get(field_name)
    if bounds is None:
        return True
    try:
        v = float(value)
        return bounds[0] <= v <= bounds[1]
    except (TypeError, ValueError):
        return False


def guard_llm_output(output: dict[str, Any], context: str = "") -> dict[str, Any]:
    """
    Scan LLM output for hallucination signals.
    Returns the output with a 'hallucination_flags' key added.
    """
    flags: list[str] = []

    # Check string fields
    for key, val in output.items():
        if isinstance(val, str):
            matches = check_for_hallucination(val)
            if matches:
                flags.extend([f"{key}: {m}" for m in matches])

    # Check confidence
    conf = output.get("confidence")
    if conf is not None and not validate_numeric_field("confidence", conf):
        flags.append(f"confidence out of bounds: {conf}")

    if flags:
        logger.warning("Hallucination flags detected in %s: %s", context, flags)
        output["hallucination_flags"] = flags
        # Penalise confidence
        if "confidence" in output:
            output["confidence"] = max(0.0, float(output["confidence"]) - 0.2 * len(flags))
    else:
        output["hallucination_flags"] = []

    return output
