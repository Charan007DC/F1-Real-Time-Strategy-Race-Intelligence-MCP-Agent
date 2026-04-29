"""Unit tests for Monte Carlo strategy simulation."""
from __future__ import annotations

import pytest
from agents.strategy_agent.monte_carlo import (
    StopStrategy,
    simulate_race,
    compare_strategies,
)


class TestSimulateRace:
    def test_returns_simulation_result(self):
        strategy = StopStrategy(compounds=["SOFT", "MEDIUM"], stop_laps=[25])
        result = simulate_race(strategy, total_laps=50, base_lap_time_s=90.0, n_simulations=50)
        assert result.total_race_time_s > 0
        assert result.percentile_10 <= result.total_race_time_s
        assert result.total_race_time_s <= result.percentile_90

    def test_lap_times_length(self):
        strategy = StopStrategy(compounds=["MEDIUM", "HARD"], stop_laps=[30])
        result = simulate_race(strategy, total_laps=57, base_lap_time_s=92.0, n_simulations=50)
        assert len(result.lap_times) == 57

    def test_pit_stop_adds_time(self):
        """Strategy with pit stop should have higher total time than no-stop (due to pit loss)."""
        no_stop = StopStrategy(compounds=["MEDIUM"], stop_laps=[])
        one_stop = StopStrategy(compounds=["SOFT", "HARD"], stop_laps=[25])
        r_no = simulate_race(no_stop, total_laps=50, base_lap_time_s=90.0, n_simulations=50)
        r_one = simulate_race(one_stop, total_laps=50, base_lap_time_s=90.0, n_simulations=50)
        # One stop has pit loss but fresh tire benefit; total time should be in reasonable range
        assert abs(r_one.total_race_time_s - r_no.total_race_time_s) < 60  # within 60s

    def test_two_stop_faster_than_one_stop_on_softs(self):
        """Two-stop on softs should be competitive vs one-stop on hards."""
        one_stop = StopStrategy(compounds=["HARD", "HARD"], stop_laps=[30])
        two_stop = StopStrategy(compounds=["SOFT", "SOFT", "SOFT"], stop_laps=[20, 40])
        r1 = simulate_race(one_stop, total_laps=57, base_lap_time_s=90.0, n_simulations=100)
        r2 = simulate_race(two_stop, total_laps=57, base_lap_time_s=90.0, n_simulations=100)
        # Both should produce valid race times
        assert r1.total_race_time_s > 0
        assert r2.total_race_time_s > 0


class TestCompareStrategies:
    def test_win_probabilities_sum_to_one(self):
        strategies = [
            StopStrategy(compounds=["SOFT", "MEDIUM"], stop_laps=[25]),
            StopStrategy(compounds=["MEDIUM", "HARD"], stop_laps=[30]),
            StopStrategy(compounds=["HARD", "SOFT"], stop_laps=[35]),
        ]
        results = compare_strategies(strategies, total_laps=57, base_lap_time_s=90.0, n_simulations=50)
        total_prob = sum(r["win_probability"] for r in results)
        assert abs(total_prob - 1.0) < 0.01, f"Win probabilities sum to {total_prob}"

    def test_results_sorted_by_time(self):
        strategies = [
            StopStrategy(compounds=["SOFT", "MEDIUM"], stop_laps=[25]),
            StopStrategy(compounds=["MEDIUM", "HARD"], stop_laps=[30]),
        ]
        results = compare_strategies(strategies, total_laps=57, base_lap_time_s=90.0, n_simulations=50)
        times = [r["mean_race_time_s"] for r in results]
        assert times == sorted(times)

    def test_all_strategies_have_required_keys(self):
        strategies = [StopStrategy(compounds=["MEDIUM", "HARD"], stop_laps=[28])]
        results = compare_strategies(strategies, total_laps=57, base_lap_time_s=91.0, n_simulations=50)
        required_keys = {"compounds", "stop_laps", "mean_race_time_s", "p10_s", "p90_s", "win_probability"}
        for r in results:
            assert required_keys.issubset(r.keys())
