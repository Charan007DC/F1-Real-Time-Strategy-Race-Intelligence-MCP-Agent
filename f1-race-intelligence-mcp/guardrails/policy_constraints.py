"""Policy constraints — enforce F1 regulatory and safety rules on outputs."""
from __future__ import annotations

import logging
from typing import Any

logger = logging.getLogger(__name__)

# Pit lane speed limit (km/h) — FIA Sporting Regulations Article 34.7
PIT_LANE_SPEED_LIMIT = 80.0

# Minimum tire compounds required per race (FIA Sporting Regulations Article 30.5)
MIN_COMPOUNDS_REQUIRED = 2

# Maximum stint length before mandatory pit (approximate, varies by compound)
MAX_STINT_LAPS: dict[str, int] = {
    "SOFT": 35,
    "MEDIUM": 45,
    "HARD": 55,
    "INTERMEDIATE": 40,
    "WET": 40,
}


class PolicyViolation(Exception):
    """Raised when a strategy violates FIA policy constraints."""
    pass


def validate_strategy_policy(strategy: dict[str, Any]) -> dict[str, Any]:
    """
    Validate a strategy dict against FIA policy constraints.
    Returns the strategy with a 'policy_violations' key.
    """
    violations: list[str] = []
    warnings: list[str] = []

    compounds = strategy.get("compounds", [])
    stop_laps = strategy.get("stop_laps", [])

    # Rule: minimum 2 different compounds must be used in dry conditions
    unique_compounds = set(c.upper() for c in compounds if c.upper() in {"SOFT", "MEDIUM", "HARD"})
    if len(unique_compounds) < MIN_COMPOUNDS_REQUIRED and len(compounds) > 1:
        violations.append(
            f"Must use at least {MIN_COMPOUNDS_REQUIRED} different dry compounds. "
            f"Planned: {list(unique_compounds)}"
        )

    # Rule: at least one pit stop required (unless wet race)
    all_wet = all(c.upper() in {"INTERMEDIATE", "WET"} for c in compounds)
    if not stop_laps and not all_wet:
        violations.append("At least one pit stop is mandatory in dry conditions.")

    # Rule: check stint lengths
    if compounds and stop_laps:
        prev_lap = 0
        for i, stop_lap in enumerate(stop_laps):
            stint_len = stop_lap - prev_lap
            compound = compounds[i].upper() if i < len(compounds) else "MEDIUM"
            max_len = MAX_STINT_LAPS.get(compound, 50)
            if stint_len > max_len:
                warnings.append(
                    f"Stint {i+1} on {compound} is {stint_len} laps (recommended max: {max_len})"
                )
            prev_lap = stop_lap

    strategy["policy_violations"] = violations
    strategy["policy_warnings"] = warnings
    strategy["policy_compliant"] = len(violations) == 0

    if violations:
        logger.warning("Policy violations detected: %s", violations)

    return strategy


def validate_pit_speed(speed_kmh: float) -> bool:
    """Check if a reported pit lane speed is within limits."""
    return speed_kmh <= PIT_LANE_SPEED_LIMIT
