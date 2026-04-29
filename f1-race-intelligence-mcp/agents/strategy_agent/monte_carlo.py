"""Monte Carlo race strategy simulation engine."""
from __future__ import annotations

import logging
import random
from dataclasses import dataclass, field
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)

# Compound performance deltas relative to MEDIUM (seconds per lap)
COMPOUND_DELTA: dict[str, float] = {
    "SOFT": -0.4,
    "MEDIUM": 0.0,
    "HARD": 0.3,
    "INTERMEDIATE": 1.5,
    "WET": 3.0,
}

# Degradation rates (seconds per lap per lap on tire)
COMPOUND_DEG_RATE: dict[str, float] = {
    "SOFT": 0.12,
    "MEDIUM": 0.07,
    "HARD": 0.04,
    "INTERMEDIATE": 0.05,
    "WET": 0.03,
}


@dataclass
class StopStrategy:
    """A single pit stop strategy definition."""
    compounds: list[str]  # e.g. ["SOFT", "MEDIUM"]
    stop_laps: list[int]  # lap numbers to pit


@dataclass
class SimulationResult:
    strategy: StopStrategy
    total_race_time_s: float
    lap_times: list[float]
    pit_laps: list[int]
    percentile_10: float
    percentile_90: float
    win_probability: float


def simulate_race(
    strategy: StopStrategy,
    total_laps: int,
    base_lap_time_s: float,
    pit_loss_s: float = 22.0,
    sc_probability: float = 0.15,
    n_simulations: int = 500,
) -> SimulationResult:
    """
    Run Monte Carlo simulation for a given strategy.
    Incorporates lap time variance, tire degradation, and SC probability.
    """
    race_times: list[float] = []

    for _ in range(n_simulations):
        total_time = 0.0
        current_compound_idx = 0
        current_compound = strategy.compounds[0]
        tire_age = 0
        sc_active = False

        for lap in range(1, total_laps + 1):
            # Check if pitting this lap
            if lap in strategy.stop_laps and current_compound_idx < len(strategy.compounds) - 1:
                total_time += pit_loss_s
                current_compound_idx += 1
                current_compound = strategy.compounds[current_compound_idx]
                tire_age = 0

            # Base lap time with compound delta
            compound_delta = COMPOUND_DELTA.get(current_compound, 0.0)
            deg = COMPOUND_DEG_RATE.get(current_compound, 0.07) * tire_age

            # Random variance: ±0.3s normally distributed
            variance = random.gauss(0, 0.15)

            # Safety car: random 30% chance of SC lap (slower)
            sc_lap_delta = 0.0
            if not sc_active and random.random() < sc_probability / total_laps:
                sc_active = True
            if sc_active:
                sc_lap_delta = 15.0  # SC lap ~15s slower
                if random.random() < 0.3:  # SC ends
                    sc_active = False

            lap_time = base_lap_time_s + compound_delta + deg + variance + sc_lap_delta
            total_time += max(lap_time, base_lap_time_s * 0.95)  # floor
            tire_age += 1

        race_times.append(total_time)

    arr = np.array(race_times)
    mean_time = float(arr.mean())

    # Deterministic lap times for the median scenario
    lap_times_det = _deterministic_lap_times(strategy, total_laps, base_lap_time_s, pit_loss_s)

    return SimulationResult(
        strategy=strategy,
        total_race_time_s=mean_time,
        lap_times=lap_times_det,
        pit_laps=strategy.stop_laps,
        percentile_10=float(np.percentile(arr, 10)),
        percentile_90=float(np.percentile(arr, 90)),
        win_probability=0.0,  # set externally when comparing strategies
    )


def _deterministic_lap_times(
    strategy: StopStrategy,
    total_laps: int,
    base_lap_time_s: float,
    pit_loss_s: float,
) -> list[float]:
    lap_times = []
    compound_idx = 0
    tire_age = 0

    for lap in range(1, total_laps + 1):
        if lap in strategy.stop_laps and compound_idx < len(strategy.compounds) - 1:
            compound_idx += 1
            tire_age = 0

        compound = strategy.compounds[compound_idx]
        delta = COMPOUND_DELTA.get(compound, 0.0)
        deg = COMPOUND_DEG_RATE.get(compound, 0.07) * tire_age
        pit_penalty = pit_loss_s if lap in strategy.stop_laps else 0.0

        lap_times.append(round(base_lap_time_s + delta + deg + pit_penalty, 3))
        tire_age += 1

    return lap_times


def compare_strategies(
    strategies: list[StopStrategy],
    total_laps: int,
    base_lap_time_s: float,
    pit_loss_s: float = 22.0,
    n_simulations: int = 500,
) -> list[dict[str, Any]]:
    """Compare multiple strategies and assign win probabilities."""
    results = [
        simulate_race(s, total_laps, base_lap_time_s, pit_loss_s, n_simulations=n_simulations)
        for s in strategies
    ]

    # Win probability: fraction of simulations where this strategy is fastest
    # Approximate via inverse of mean time rank
    times = [r.total_race_time_s for r in results]
    min_time = min(times)
    total_inv = sum(1.0 / (t - min_time + 1.0) for t in times)

    output = []
    for r in results:
        win_prob = (1.0 / (r.total_race_time_s - min_time + 1.0)) / total_inv
        output.append({
            "compounds": r.strategy.compounds,
            "stop_laps": r.strategy.stop_laps,
            "mean_race_time_s": round(r.total_race_time_s, 2),
            "p10_s": round(r.percentile_10, 2),
            "p90_s": round(r.percentile_90, 2),
            "win_probability": round(win_prob, 4),
            "lap_times_sample": r.lap_times[:5],  # first 5 laps for preview
        })

    output.sort(key=lambda x: x["mean_race_time_s"])
    return output
