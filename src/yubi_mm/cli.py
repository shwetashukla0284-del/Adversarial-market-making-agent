from __future__ import annotations

import argparse
import sys
from pathlib import Path

from yubi_mm.simulation import run_benchmark, to_json


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="yubi-market-maker",
        description="Run a deterministic, adversarial market-making benchmark.",
    )
    parser.add_argument("--steps", type=int, default=20_000, help="events per scenario (default: 20000)")
    parser.add_argument("--trials", type=int, default=5, help="independent seed trials (default: 5)")
    parser.add_argument("--seed", type=int, default=7, help="base RNG seed")
    parser.add_argument("--json", type=Path, help="also save the full report to this path")
    args = parser.parse_args(argv)
    if args.steps <= 0:
        parser.error("--steps must be positive")
    if args.trials <= 0:
        parser.error("--trials must be positive")

    report = run_benchmark(steps=args.steps, seed=args.seed, trials=args.trials)
    aggregate = report["aggregate"]
    print("Yubi Market-Making Challenge | deterministic synthetic benchmark")
    print(
        f"Base seed: {args.seed} | Trials: {args.trials} | "
        f"Events/scenario/trial: {args.steps:,} | Runtime deps: none"
    )
    print()
    print(
        f"{'Scenario':<16} {'Adaptive avg':>13} {'Static avg':>12} "
        f"{'Delta avg':>10} {'Delta 95% CI':>25} {'Sharpe':>8} {'Worst DD':>10}"
    )
    print("-" * 105)
    for row in report["scenario_summaries"]:
        interval = row["paired_delta_ci95"]
        ci_text = f"[{interval[0]:.1f}, {interval[1]:.1f}]" if interval else "n/a (one trial)"
        print(
            f"{row['scenario']:<16} {row['adaptive_pnl_mean']:>13.3f} "
            f"{row['baseline_pnl_mean']:>12.3f} {row['paired_delta_mean']:>10.3f} "
            f"{ci_text:>25} {row['adaptive_sharpe_mean']:>8.3f} "
            f"{row['adaptive_worst_drawdown']:>10.3f}"
        )
    print("-" * 105)
    aggregate_ci = aggregate["pnl_delta_vs_static_ci95"]
    aggregate_ci_text = (
        f"[{aggregate_ci[0]:.1f}, {aggregate_ci[1]:.1f}]"
        if aggregate_ci
        else "n/a (one trial)"
    )
    print(
        f"Mean portfolio PnL: {aggregate['mean_portfolio_pnl']:.3f} "
        f"(static {aggregate['mean_baseline_portfolio_pnl']:.3f}) | "
        f"Mean paired delta: {aggregate['pnl_delta_vs_static_mean']:.3f} "
        f"95% CI {aggregate_ci_text} | Positive trials: "
        f"{aggregate['adaptive_win_rate']:.0%} | Worst DD: "
        f"{aggregate['worst_max_drawdown']:.3f} | Throughput: "
        f"{aggregate['throughput_steps_per_second']:,.0f} events/s"
    )
    if args.json:
        try:
            args.json.write_text(to_json(report) + "\n", encoding="utf-8")
        except OSError as exc:
            print(f"Could not write report to {args.json}: {exc}", file=sys.stderr)
            return 2
        print(f"Full report: {args.json}")
    return 0
