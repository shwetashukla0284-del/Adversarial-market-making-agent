from __future__ import annotations

import json
import math
import random
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from yubi_mm.models import MarketState, Quote, Scenario, StrategyConfig
from yubi_mm.simulation import MarketSimulator, run_benchmark, to_json
from yubi_mm.strategy import MarketMakingStrategy


class StrategyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.config = StrategyConfig()
        self.strategy = MarketMakingStrategy(self.config)
        self.state = MarketState(0, 100.0, 0.05, 0.0)

    def test_quotes_are_ordered_tick_aligned_and_risk_sized(self) -> None:
        for inventory in (-50, -49, -10, 0, 10, 49, 50):
            with self.subTest(inventory=inventory):
                quote = self.strategy.quote(self.state, inventory)
                self.assertGreater(quote.bid, 0)
                self.assertGreater(quote.ask, quote.bid)
                self.assertAlmostEqual(quote.bid / self.config.tick_size, round(quote.bid / self.config.tick_size))
                self.assertAlmostEqual(quote.ask / self.config.tick_size, round(quote.ask / self.config.tick_size))
                self.assertLessEqual(quote.bid_size, self.config.inventory_limit - inventory)
                self.assertLessEqual(quote.ask_size, self.config.inventory_limit + inventory)
                self.assertLessEqual(quote.bid_size, self.config.max_quote_size)
                self.assertLessEqual(quote.ask_size, self.config.max_quote_size)

    def test_inventory_and_toxicity_skew_quotes_in_expected_directions(self) -> None:
        flat = self.strategy.quote(self.state, 0)
        long = self.strategy.quote(self.state, 20)
        short = self.strategy.quote(self.state, -20)
        buy_signal = self.strategy.quote(MarketState(1, 100.0, 0.05, 0.8), 0)
        sell_signal = self.strategy.quote(MarketState(1, 100.0, 0.05, -0.8), 0)
        self.assertLess(long.reservation_price, flat.reservation_price)
        self.assertGreater(short.reservation_price, flat.reservation_price)
        self.assertGreater(buy_signal.reservation_price, flat.reservation_price)
        self.assertLess(sell_signal.reservation_price, flat.reservation_price)
        self.assertGreater(buy_signal.half_spread, flat.half_spread)
        self.assertEqual(buy_signal.ask_size, 0)
        self.assertEqual(sell_signal.bid_size, 0)
        threshold_signal = self.strategy.quote(MarketState(1, 100.0, 0.05, 0.35), 0)
        self.assertEqual(threshold_signal.ask_size, 0)

    def test_rejects_invalid_market_data_and_inventory(self) -> None:
        with self.assertRaises(ValueError):
            self.strategy.quote(MarketState(0, float("nan"), 0.1, 0.0), 0)
        with self.assertRaises(ValueError):
            self.strategy.quote(MarketState(0, 100.0, 0.1, 1.1), 0)
        with self.assertRaises(ValueError):
            self.strategy.quote(self.state, self.config.inventory_limit + 1)
        with self.assertRaises(ValueError):
            self.strategy.quote(self.state, 1.5)

    def test_inventory_budget_contracts_when_volatility_and_toxicity_rise(self) -> None:
        calm = self.strategy.quote(MarketState(0, 100.0, 0.03, 0.0), 0)
        stressed = self.strategy.quote(MarketState(1, 100.0, 0.2, 0.8), 0)
        self.assertLess(stressed.risk_limit, calm.risk_limit)
        self.assertLess(stressed.bid_size + stressed.ask_size, calm.bid_size + calm.ask_size)

    def test_strategy_configuration_rejects_zero_risk_threshold(self) -> None:
        with self.assertRaises(ValueError):
            StrategyConfig(volatility_risk_threshold=0)
        with self.assertRaises(ValueError):
            StrategyConfig(inventory_limit=10.5)
        with self.assertRaises(ValueError):
            StrategyConfig(toxicity_limit_reduction=1.1)

    def test_randomized_market_states_preserve_quote_and_dynamic_risk_invariants(self) -> None:
        rng = random.Random(20261206)
        for _ in range(500):
            inventory = rng.randint(-self.config.inventory_limit, self.config.inventory_limit)
            state = MarketState(
                step=rng.randrange(100_000),
                mid_price=rng.uniform(0.01, 1_000_000),
                volatility=rng.uniform(0, 0.5),
                order_imbalance=rng.uniform(-1, 1),
            )
            quote = self.strategy.quote(state, inventory)
            self.assertTrue(math.isfinite(quote.bid))
            self.assertTrue(math.isfinite(quote.ask))
            self.assertGreater(quote.bid, 0)
            self.assertGreater(quote.ask, quote.bid)
            self.assertLessEqual(quote.bid_size, self.config.max_quote_size)
            self.assertLessEqual(quote.ask_size, self.config.max_quote_size)
            if inventory > quote.risk_limit:
                self.assertEqual(quote.bid_size, 0)
            else:
                self.assertLessEqual(quote.bid_size, quote.risk_limit - inventory)
            if inventory < -quote.risk_limit:
                self.assertEqual(quote.ask_size, 0)
            else:
                self.assertLessEqual(quote.ask_size, quote.risk_limit + inventory)


class SimulationTests(unittest.TestCase):
    def test_replay_is_deterministic_even_when_runs_are_interleaved(self) -> None:
        simulator = MarketSimulator()
        scenario = Scenario("repeatable", volatility=0.08, toxic_flow=0.6)
        first = simulator.run(scenario, steps=800, seed=41)
        simulator.run(Scenario("other", volatility=0.2, toxic_flow=0.9), steps=100, seed=9)
        second = simulator.run(scenario, steps=800, seed=41)
        self.assertEqual(first.pnl, second.pnl)
        self.assertEqual(first.fills, second.fills)
        self.assertEqual(first.max_abs_inventory, second.max_abs_inventory)

    def test_inventory_limit_survives_extreme_toxic_flow_and_price_jumps(self) -> None:
        simulator = MarketSimulator()
        scenario = Scenario(
            "stress",
            volatility=0.25,
            toxic_flow=1.0,
            jump_probability=0.15,
            jump_size=3.0,
        )
        result = simulator.run(scenario, steps=4_000, seed=3)
        self.assertLessEqual(result.max_abs_inventory, result.inventory_limit)
        self.assertGreater(result.fills, 0)
        self.assertTrue(math.isfinite(result.pnl))
        self.assertGreaterEqual(result.max_drawdown, 0)

    def test_rejects_invalid_run_parameters(self) -> None:
        simulator = MarketSimulator()
        with self.assertRaises(ValueError):
            simulator.run(Scenario("ok", volatility=0.1), steps=0)
        with self.assertRaises(ValueError):
            simulator.run(Scenario("ok", volatility=0.1), initial_mid=0)

    def test_wider_quotes_reduce_fills_on_the_same_market_stream(self) -> None:
        scenario = Scenario("paired", volatility=0.08, toxic_flow=0.2)
        narrow = MarketSimulator(config=StrategyConfig(base_half_spread=0.01))
        wide = MarketSimulator(config=StrategyConfig(base_half_spread=0.2))
        narrow_result = narrow.run(scenario, steps=2_000, seed=19)
        wide_result = wide.run(scenario, steps=2_000, seed=19)
        self.assertLess(wide_result.fills, narrow_result.fills)

    def test_strategy_observes_only_previously_generated_order_flow(self) -> None:
        class RecordingStrategy(MarketMakingStrategy):
            def __init__(self) -> None:
                super().__init__()
                self.observed_states: list[MarketState] = []

            def quote(self, state: MarketState, inventory: int) -> Quote:
                self.observed_states.append(state)
                return super().quote(state, inventory)

        strategy = RecordingStrategy()
        simulator = MarketSimulator(strategy=strategy)
        simulator.run(Scenario("flow-timing", volatility=0.1, toxic_flow=1.0), steps=2, seed=9)
        self.assertEqual(strategy.observed_states[0].order_imbalance, 0)
        self.assertEqual(abs(strategy.observed_states[1].order_imbalance), 1)

    def test_benchmark_reports_reproducible_paired_intervals(self) -> None:
        scenario = Scenario("ci-check", volatility=0.04, toxic_flow=0.2)
        report = run_benchmark(steps=100, seed=5, trials=3, scenarios=(scenario,))
        repeated = run_benchmark(steps=100, seed=5, trials=3, scenarios=(scenario,))
        summary = report["scenario_summaries"][0]
        self.assertEqual(len(report["results"]), 3)
        self.assertEqual(
            [run["trial_index"] for run in report["results"]],
            [0, 1, 2],
        )
        self.assertEqual(summary, repeated["scenario_summaries"][0])
        self.assertEqual(summary["trials"], 3)
        self.assertLessEqual(summary["paired_delta_ci95"][0], summary["paired_delta_mean"])
        self.assertGreaterEqual(summary["paired_delta_ci95"][1], summary["paired_delta_mean"])
        self.assertEqual(len(json.loads(to_json(report))["results"]), 3)

    def test_benchmark_rejects_zero_trials(self) -> None:
        with self.assertRaises(ValueError):
            run_benchmark(steps=10, trials=0)
        with self.assertRaises(ValueError):
            run_benchmark(steps=10, trials=1.5)
        with self.assertRaises(ValueError):
            run_benchmark(steps=10, seed=2.5)

    def test_mean_reversion_scenario_moves_toward_its_target(self) -> None:
        simulator = MarketSimulator()
        scenario = Scenario(
            "deterministic-reversion",
            volatility=0.0,
            mean_reversion_speed=0.1,
            mean_reversion_target=100.0,
        )
        result = simulator.run(scenario, steps=10, seed=2, initial_mid=110.0)
        self.assertLess(abs(result.ending_mid_price - 100.0), 10.0)


if __name__ == "__main__":
    unittest.main()
