# Yubi Market-Making Challenge

Problem 3: **Adversarial Market-Making Agent** (the assignment's bonus Yubi Market-Making Challenge).

A reproducible, dependency-free market-making strategy and synthetic exchange for stress-testing spread capture, inventory risk, and adverse selection. This is a research simulation: it does not connect to a broker, place live orders, or claim that simulated returns predict real performance.

## Run it

From this directory, the one-command evaluation run prints four scenarios and quantitative metrics:

```bash
python run.py --steps 20000 --seed 7 --trials 5
```

The default evaluates five independent seeds per scenario. Save machine-readable results with `--json results.json`. The CLI reports per-scenario mean PnL, paired differences against a static-spread baseline, 95% paired t-intervals, Sharpe, worst drawdown, and overall positive-trial rate. The report retains individual runs and measured throughput.

Optional package install (pinned build backend, no runtime dependencies):

```bash
python -m pip install .
yubi-market-maker --steps 20000 --seed 7 --trials 5
```

## Development benchmark

On the development host (Python 3.12.10 / Windows / Intel Core Ultra 5 125U), the five-trial, 20,000-event-per-scenario run (base seed 7) produced mean portfolio PnL **928.65** vs. **-351.56** for the paired static-spread baseline, mean paired delta **+1,280.20** (95% CI **[1,157.9, 1,402.5]**), and a positive aggregate delta on all five sampled trials. The 10,000-event-per-scenario holdout (base seed 23) produced mean delta **+725.67** (95% CI **[625.0, 826.3]**) with positive deltas on all five sampled trials. The calm-regime interval includes zero in both evaluations. Reports record measured paired throughput; timings varied with host load. Figures are synthetic; confidence intervals describe only sampled-seed variation and do not establish live-market profitability or tournament performance.

The default-seed report is in [`benchmark.json`](benchmark.json); the independent base-seed 23, 10,000-event-per-scenario holdout is in [`holdout-benchmark.json`](holdout-benchmark.json). Reports include host, scenarios, strategy parameters, fees, seeds, per-run metrics, and confidence intervals.

Docker uses a pinned Python base image, needs no package installation, and runs as an unprivileged numeric user:

```bash
docker build -t yubi-market-maker .
docker run --rm yubi-market-maker
```

## Test

```bash
python -m unittest discover -s tests -v
```

With Docker:

```bash
docker run --rm --entrypoint python yubi-market-maker -m unittest discover -s /app/tests -v
```

## Architecture and execution flow

1. Independent seeded random streams generate price changes, customer side, fill decisions, and fill sizes. Price changes combine drift, optional mean reversion, Gaussian noise, and jumps, so strategy comparisons share the same exogenous path.
2. Before that move is realized, the strategy receives only the current mid, trailing realized volatility, and trailing signed market-order-flow imbalance. It does not receive the hidden regime or future move.
3. Inventory and the observable flow signal adjust a reservation price; volatility and absolute imbalance widen the spread.
4. The strategy rounds the bid down and ask up to the configured tick and sizes each side against remaining inventory capacity.
5. A seeded customer-flow event may execute against the displayed quote. Its fill probability decays exponentially with the price distance between the relevant quote and the next reference mid, scaled by scenario liquidity. Cash, inventory, and marked-to-market equity update in a single-threaded event loop.
6. Five deterministic seeds per regime produce paired performance means and 95% confidence intervals in a JSON-serializable report.

`src/yubi_mm/models.py` holds immutable market, quote, fill, scenario, and risk configuration types. `strategy.py` is the pure quoting policy. `simulation.py` owns exchange events, reproducibility, accounting, and metrics. `cli.py` provides the operator entry point.

## Strategy

For mid-price \(m\), inventory \(q\), observed signed flow imbalance \(I \in [-1,1]\), and trailing absolute-return volatility \(\sigma\):

- Reservation price: \(r = m - \alpha q + \beta I \sigma\)
- Half-spread: \(h = h_0 + \lambda \sigma + \eta |I|\)
- Bid/ask: \(b = \lfloor(r-h)/\tau\rfloor\tau\), \(a = \lceil(r+h)/\tau\rceil\tau\), where \(\tau\) is tick size.
- The inventory budget contracts as trailing volatility and absolute flow imbalance rise. Bid/ask capacity is bounded by the current budget and remaining room on that side.

Positive inventory lowers the reservation price to encourage selling; positive recent buy pressure raises it to reduce adverse selection. Beyond a configurable flow-imbalance threshold, the strategy suppresses quotes on the side most exposed to informed flow. A separate adaptive inventory budget reduces permitted exposure when either volatility or flow toxicity increases. This is a transparent baseline, not a claim that the parameters are universally optimal.

## Risk invariants and limitations

- Quotes must be finite, positive, and uncrossed; bid and ask sizes cannot exceed configured size or remaining inventory capacity.
- Inventory is constrained to `[-inventory_limit, +inventory_limit]`; orders are sized before fills so a fill cannot breach the hard limit. The strategy also contracts its quoting budget under volatile or toxic conditions and quotes only to reduce inventory when outside that tighter budget.
- Each run uses independent seeded random streams for prices, customer-side flow, arrivals, and sizes. Replaying a seed and inputs reproduces fill and PnL outcomes, independent of other runs.
- The simulator processes events serially. Parallel evaluation is safe across independent runs; a shared account/order book would need explicit synchronization and event ordering.
- Synthetic regimes are stress cases, not historical calibration. Sharpe is the event-return Sharpe scaled by the square root of the simulated event count; it is not annualized. PnL, drawdown, and throughput are simulated measurements, not live-market evidence.
- Each scenario is paired against a fixed-spread baseline on the same price and customer-flow streams. This is a relative synthetic comparison, not a claim of market outperformance.

The test suite covers quote/tick/risk sizing, invalid market state, signal direction, deterministic replay, severe toxic flow, jumps, price-sensitive execution, and accounting output bounds.

## Reproducibility

- Runtime: Python 3.12+; standard library only; no runtime dependencies.
- Optional package build: `setuptools==84.2.1` is pinned as the PEP 517 build backend. The Docker and `run.py` paths do not install packages.
- Container base: `python:3.12.16-slim` (exact Python patch release).
- Inputs: deterministic scenario definitions in `src/yubi_mm/simulation.py`; base seed `7`; five trials and 20,000 events per scenario per trial by default.
- Confidence interval: two-sided 95% Student-t interval for the mean paired PnL difference across independent seeds; assumes seed-level differences are approximately independent and normally distributed. Individual seed results are retained for scrutiny.
- For the exact evaluation result, preserve the command, Python version, seed, event count, and output JSON alongside the submitted commit.

See [`SUBMISSION.md`](SUBMISSION.md) for the concise engineering write-up and fields to complete before submission.
