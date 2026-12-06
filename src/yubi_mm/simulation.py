from __future__ import annotations

import json
import math
import platform
import random
import statistics
import time
from collections import deque
from dataclasses import asdict, dataclass
from typing import Any

from yubi_mm.models import Fill, MarketState, Scenario, StrategyConfig
from yubi_mm.strategy import MarketMakingStrategy

DEFAULT_SCENARIOS = (
    Scenario("calm", volatility=0.035, toxic_flow=0.08),
    Scenario("volatile", volatility=0.12, toxic_flow=0.18, jump_probability=0.006, jump_size=0.7),
    Scenario("toxic-trend", volatility=0.08, trend=0.008, toxic_flow=0.85, jump_probability=0.01, jump_size=0.9),
    Scenario(
        "reversal",
        volatility=0.1,
        mean_reversion_speed=0.04,
        mean_reversion_target=100.0,
        toxic_flow=0.55,
        jump_probability=0.015,
        jump_size=0.8,
    ),
)


@dataclass(frozen=True, slots=True)
class RunMetrics:
    scenario: str
    seed: int
    steps: int
    fills: int
    fill_rate: float
    pnl: float
    sharpe: float
    max_drawdown: float
    ending_mid_price: float
    ending_inventory: int
    max_abs_inventory: int
    inventory_limit: int
    runtime_seconds: float
    steps_per_second: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class MarketSimulator:
    """Single-threaded event loop; each run owns its RNG for repeatable replay."""

    def __init__(
        self,
        strategy: MarketMakingStrategy | None = None,
        *,
        config: StrategyConfig | None = None,
        fee_per_unit: float = 0.002,
    ) -> None:
        if fee_per_unit < 0 or not math.isfinite(fee_per_unit):
            raise ValueError("fee_per_unit must be finite and non-negative")
        if strategy is not None and config is not None:
            raise ValueError("pass either strategy or config, not both")
        self.strategy = strategy or MarketMakingStrategy(config)
        self.fee_per_unit = fee_per_unit

    def run(
        self,
        scenario: Scenario,
        *,
        steps: int = 20_000,
        seed: int = 7,
        initial_mid: float = 100.0,
    ) -> RunMetrics:
        if type(steps) is not int or steps <= 0:
            raise ValueError("steps must be positive")
        if type(seed) is not int:
            raise ValueError("seed must be an integer")
        if not math.isfinite(initial_mid) or initial_mid <= 0:
            raise ValueError("initial_mid must be finite and positive")

        started = time.perf_counter()
        price_rng = random.Random(seed ^ 0xA341316C)
        flow_rng = random.Random(seed ^ 0xC8013EA4)
        arrival_rng = random.Random(seed ^ 0xAD90777D)
        size_rng = random.Random(seed ^ 0x7E95761E)
        config = self.strategy.config
        mid = initial_mid
        cash = 0.0
        inventory = 0
        fills = 0
        max_abs_inventory = 0
        flow_history: deque[int] = deque(maxlen=32)
        return_history: deque[float] = deque(maxlen=64)
        prior_equity = 0.0
        return_count = 0
        mean_return = 0.0
        return_m2 = 0.0
        peak_equity = 0.0
        max_drawdown = 0.0

        for step in range(steps):
            volatility = statistics.fmean(abs(x) for x in return_history) if return_history else scenario.volatility
            imbalance = sum(flow_history) / len(flow_history) if flow_history else 0.0
            state = MarketState(step, mid, volatility, imbalance)
            quote = self.strategy.quote(state, inventory)
            self._assert_quote(quote, config)

            move = (
                scenario.trend
                + scenario.mean_reversion_speed * (scenario.mean_reversion_target - mid)
                + price_rng.gauss(0.0, scenario.volatility)
            )
            if price_rng.random() < scenario.jump_probability:
                move += math.copysign(scenario.jump_size, price_rng.choice((-1, 1)))
            next_mid = max(config.tick_size, mid + move)

            informed_direction = 1 if move > 0 else -1 if move < 0 else flow_rng.choice((-1, 1))
            if flow_rng.random() < scenario.toxic_flow:
                aggressor = informed_direction
            else:
                aggressor = flow_rng.choice((-1, 1))
            flow_history.append(aggressor)

            liquidity_scale = max(0.08, scenario.volatility * 1.5)
            quote_distance = (
                max(quote.ask - next_mid, 0.0)
                if aggressor > 0
                else max(next_mid - quote.bid, 0.0)
            )
            fill_probability = min(
                0.75,
                (0.38 + 0.12 * abs(imbalance)) * math.exp(-quote_distance / liquidity_scale),
            )
            if arrival_rng.random() < fill_probability:
                if aggressor > 0 and quote.ask_size:
                    quantity = size_rng.randint(1, quote.ask_size)
                    fill = Fill("sell", quote.ask, quantity)
                elif aggressor < 0 and quote.bid_size:
                    quantity = size_rng.randint(1, quote.bid_size)
                    fill = Fill("buy", quote.bid, quantity)
                else:
                    fill = None

                if fill is not None:
                    if fill.maker_side == "buy":
                        cash -= fill.price * fill.quantity
                        inventory += fill.quantity
                    else:
                        cash += fill.price * fill.quantity
                        inventory -= fill.quantity
                    cash -= self.fee_per_unit * fill.quantity
                    fills += 1
                    if abs(inventory) > config.inventory_limit:
                        raise RuntimeError("inventory limit invariant violated")
            max_abs_inventory = max(max_abs_inventory, abs(inventory))
            mid = next_mid
            return_history.append(move)
            equity = cash + inventory * mid
            step_return = equity - prior_equity
            return_count += 1
            delta = step_return - mean_return
            mean_return += delta / return_count
            return_m2 += delta * (step_return - mean_return)
            prior_equity = equity
            peak_equity = max(peak_equity, equity)
            max_drawdown = max(max_drawdown, peak_equity - equity)

        elapsed = max(time.perf_counter() - started, 1e-9)
        pnl = cash + inventory * mid
        deviation = math.sqrt(return_m2 / return_count)
        sharpe = mean_return / deviation * math.sqrt(steps) if deviation else 0.0
        return RunMetrics(
            scenario=scenario.name,
            seed=seed,
            steps=steps,
            fills=fills,
            fill_rate=fills / steps,
            pnl=pnl,
            sharpe=sharpe,
            max_drawdown=max_drawdown,
            ending_mid_price=mid,
            ending_inventory=inventory,
            max_abs_inventory=max_abs_inventory,
            inventory_limit=config.inventory_limit,
            runtime_seconds=elapsed,
            steps_per_second=steps / elapsed,
        )

    @staticmethod
    def _assert_quote(quote: Any, config: StrategyConfig) -> None:
        values = (quote.bid, quote.ask, quote.reservation_price, quote.half_spread)
        if not all(math.isfinite(value) for value in values):
            raise RuntimeError("strategy emitted a non-finite quote")
        if quote.bid <= 0 or quote.ask <= quote.bid:
            raise RuntimeError("strategy emitted a crossed or non-positive quote")
        if not 0 <= quote.bid_size <= config.max_quote_size:
            raise RuntimeError("bid size invariant violated")
        if not 0 <= quote.ask_size <= config.max_quote_size:
            raise RuntimeError("ask size invariant violated")
        if not 1 <= quote.risk_limit <= config.inventory_limit:
            raise RuntimeError("dynamic inventory limit invariant violated")


def run_benchmark(
    *,
    steps: int = 20_000,
    seed: int = 7,
    trials: int = 5,
    scenarios: tuple[Scenario, ...] = DEFAULT_SCENARIOS,
) -> dict[str, Any]:
    if type(steps) is not int or steps <= 0:
        raise ValueError("steps must be positive")
    if type(seed) is not int:
        raise ValueError("seed must be an integer")
    if type(trials) is not int or trials <= 0:
        raise ValueError("trials must be positive")
    if not scenarios:
        raise ValueError("at least one benchmark scenario is required")
    simulator = MarketSimulator()
    baseline_config = StrategyConfig(
        base_half_spread=0.06,
        volatility_spread_factor=0.0,
        toxicity_spread_factor=0.0,
        signal_skew_factor=0.0,
    )
    baseline = MarketSimulator(config=baseline_config)
    results = []
    baseline_results = []
    for trial in range(trials):
        for index, scenario in enumerate(scenarios):
            run_seed = seed + trial * len(scenarios) + index
            results.append(simulator.run(scenario, steps=steps, seed=run_seed))
            baseline_results.append(baseline.run(scenario, steps=steps, seed=run_seed))

    scenario_summaries = []
    for index, scenario in enumerate(scenarios):
        adaptive_runs = [results[trial * len(scenarios) + index] for trial in range(trials)]
        baseline_runs = [baseline_results[trial * len(scenarios) + index] for trial in range(trials)]
        deltas = [adaptive.pnl - static.pnl for adaptive, static in zip(adaptive_runs, baseline_runs)]
        delta_summary = _paired_delta_summary(deltas)
        scenario_summaries.append(
            {
                "scenario": scenario.name,
                "trials": trials,
                "adaptive_pnl_mean": statistics.fmean(run.pnl for run in adaptive_runs),
                "baseline_pnl_mean": statistics.fmean(run.pnl for run in baseline_runs),
                "paired_delta_mean": delta_summary["mean"],
                "paired_delta_sample_stddev": delta_summary["sample_stddev"],
                "paired_delta_ci95": delta_summary["ci95"],
                "adaptive_win_rate": sum(delta > 0 for delta in deltas) / trials,
                "adaptive_sharpe_mean": statistics.fmean(run.sharpe for run in adaptive_runs),
                "adaptive_worst_drawdown": max(run.max_drawdown for run in adaptive_runs),
                "adaptive_mean_fills": statistics.fmean(run.fills for run in adaptive_runs),
                "adaptive_max_abs_inventory": max(run.max_abs_inventory for run in adaptive_runs),
            }
        )

    trial_pnls = [
        sum(results[trial * len(scenarios) + index].pnl for index in range(len(scenarios)))
        for trial in range(trials)
    ]
    baseline_trial_pnls = [
        sum(
            baseline_results[trial * len(scenarios) + index].pnl
            for index in range(len(scenarios))
        )
        for trial in range(trials)
    ]
    portfolio_deltas = [
        adaptive_pnl - baseline_pnl
        for adaptive_pnl, baseline_pnl in zip(trial_pnls, baseline_trial_pnls)
    ]
    aggregate_delta = _paired_delta_summary(portfolio_deltas)
    return {
        "engine": "yubi-market-maker",
        "version": "1.0.0",
        "environment": {
            "python": platform.python_version(),
            "system": platform.system(),
            "machine": platform.machine(),
            "processor": platform.processor(),
        },
        "seed": seed,
        "trials": trials,
        "steps_per_scenario": steps,
        "runtime_dependencies": [],
        "build_dependencies": {"setuptools": "84.2.1"},
        "evaluation": {
            "scenario_definitions": [asdict(scenario) for scenario in scenarios],
            "adaptive_strategy": asdict(simulator.strategy.config),
            "static_spread_baseline": asdict(baseline_config),
            "fee_per_unit": simulator.fee_per_unit,
            "baseline_fee_per_unit": baseline.fee_per_unit,
            "flow_model": "market-order side follows next move with scenario.toxic_flow probability",
            "price_model": "drift plus mean reversion toward scenario target plus Gaussian noise and optional jumps",
            "confidence_interval": (
                "two-sided 95% paired Student-t interval for mean seed-level PnL difference; "
                "Cornish-Fisher critical-value approximation above 30 degrees of freedom"
            ),
        },
        "results": [
            {**result.to_dict(), "trial_index": index // len(scenarios)}
            for index, result in enumerate(results)
        ],
        "scenario_summaries": scenario_summaries,
        "baseline": {
            "name": "static-spread",
            "results": [
                {**result.to_dict(), "trial_index": index // len(scenarios)}
                for index, result in enumerate(baseline_results)
            ],
            "mean_portfolio_pnl": statistics.fmean(baseline_trial_pnls),
        },
        "aggregate": {
            "trials": trials,
            "mean_portfolio_pnl": statistics.fmean(trial_pnls),
            "mean_baseline_portfolio_pnl": statistics.fmean(baseline_trial_pnls),
            "mean_total_fills": statistics.fmean(
                sum(
                    results[trial * len(scenarios) + index].fills
                    for index in range(len(scenarios))
                )
                for trial in range(trials)
            ),
            "worst_max_drawdown": max(result.max_drawdown for result in results),
            "max_observed_inventory": max(result.max_abs_inventory for result in results),
            "pnl_delta_vs_static_mean": aggregate_delta["mean"],
            "pnl_delta_vs_static_sample_stddev": aggregate_delta["sample_stddev"],
            "pnl_delta_vs_static_ci95": aggregate_delta["ci95"],
            "adaptive_win_rate": sum(delta > 0 for delta in portfolio_deltas) / trials,
            "throughput_steps_per_second": round(
                2 * sum(result.steps for result in results)
                / (
                    sum(result.runtime_seconds for result in results)
                    + sum(result.runtime_seconds for result in baseline_results)
                ),
                2,
            ),
        },
    }


def _paired_delta_summary(deltas: list[float]) -> dict[str, Any]:
    mean = statistics.fmean(deltas)
    if len(deltas) < 2:
        return {"mean": mean, "sample_stddev": None, "ci95": None}

    sample_stddev = statistics.stdev(deltas)
    degrees_of_freedom = len(deltas) - 1
    t_critical_95 = (
        12.706,
        4.303,
        3.182,
        2.776,
        2.571,
        2.447,
        2.365,
        2.306,
        2.262,
        2.228,
        2.201,
        2.179,
        2.160,
        2.145,
        2.131,
        2.120,
        2.110,
        2.101,
        2.093,
        2.086,
        2.080,
        2.074,
        2.069,
        2.064,
        2.060,
        2.056,
        2.052,
        2.048,
        2.045,
        2.042,
    )
    if degrees_of_freedom <= len(t_critical_95):
        critical = t_critical_95[degrees_of_freedom - 1]
    else:
        z = 1.959963984540054
        df = degrees_of_freedom
        critical = (
            z
            + (z**3 + z) / (4 * df)
            + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * df**2)
            + (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * df**3)
        )
    margin = critical * sample_stddev / math.sqrt(len(deltas))
    return {
        "mean": mean,
        "sample_stddev": sample_stddev,
        "ci95": [mean - margin, mean + margin],
    }


def to_json(report: dict[str, Any]) -> str:
    return json.dumps(report, indent=2, sort_keys=True, allow_nan=False)
