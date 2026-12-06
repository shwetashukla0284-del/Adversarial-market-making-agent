# Problem 3 — Adversarial Market-Making Agent

**Candidate Name:** Shweta Shukla  
**Institution & Roll Identifier:** VIT Vellore | 23BCT0107  
**GitHub Repository Link:** https://github.com/shwetashukla0284-del/Adversarial-market-making-agent  
**Live Application:** https://adversarial-market-making-agent-53lfyzd6n9dmxpvt4kswrp.streamlit.app/  
**Target Commit Hash:** c049e1d289be33a9d4ec12c0dfae67ea1bae7a6c

---

## 1. Problem Definition

The objective is to design an adversarial market-making agent that quotes both sides of a market while capturing spread and controlling inventory exposure under changing volatility and informed or toxic order flow.

The agent must remain deterministic, explainable, and within hard risk limits when evaluated on unseen scenarios.

## 2. Solution Approach with Use Case

The solution implements an adaptive market-making strategy evaluated using a local synthetic exchange.

Run the evaluation using:

```bash
python run.py --steps 20000 --seed 7 --trials 5
```

The simulation evaluates four market regimes: calm, volatile, toxic-trend, and reversal.

The strategy adjusts its reservation price according to inventory and observable market-order flow. It widens quotes as volatility and flow toxicity increase.

The design prioritizes transparency and reproducibility through explicit strategy parameters rather than relying on a fitted black-box model or unavailable training data.

## 3. User Interface

The project provides both a command-line interface (CLI) and an interactive web dashboard built using Streamlit.

The CLI reports:

- Per-scenario portfolio PnL.
- Paired differences against a static-spread baseline.
- 95% confidence intervals.
- Sharpe ratio.
- Worst drawdown.
- Positive-trial rate.
- Simulation throughput.

The interactive dashboard allows users to:

- Configure simulation events, trials, and random seed.
- Execute the market-making simulation.
- View overall performance metrics.
- Compare adaptive and static-spread strategies.
- Analyze scenario-wise performance.
- Visualize PnL comparisons.
- View risk metrics.
- Download the complete JSON simulation report.

**Live Application:**

https://adversarial-market-making-agent-53lfyzd6n9dmxpvt4kswrp.streamlit.app/

Machine-readable results can be generated using:

```bash
python run.py --steps 20000 --seed 7 --trials 5 --json results.json
```

The generated JSON report contains detailed simulation results for further analysis.

## 4. System Architecture & Technical Approach

The simulation uses a deterministic, single-threaded event loop with independent seeded random-number streams.

The architecture consists of:

1. Market simulation and price generation.
2. Rolling volatility and signed market-order-flow calculations.
3. Strategy-based quote generation.
4. Inventory-aware order sizing.
5. Synthetic customer-order execution.
6. Cash, inventory, and mark-to-market accounting.
7. Performance evaluation and JSON report generation.
8. Streamlit dashboard for interactive evaluation and visualization.

Price scenarios combine drift, mean reversion, Gaussian noise, and optional jumps.

For mid-price \(m\), inventory \(q\), signed imbalance \(I\), volatility \(\sigma\), and tick size \(\tau\), the strategy calculates:

**Reservation price:**

\[
r=m-\alpha q+\beta I\sigma
\]

**Half-spread:**

\[
h=h_0+\lambda\sigma+\eta|I|
\]

**Bid and ask prices:**

\[
b=\lfloor(r-h)/\tau\rfloor\tau
\]

\[
a=\lceil(r+h)/\tau\rceil\tau
\]

The inventory budget contracts as volatility and absolute order-flow imbalance increase. Beyond a configured flow threshold, the strategy suppresses quoting on the side most exposed to informed flow.

The implementation does not require a machine-learning framework or external runtime service for its core simulation.

## 5. Invariants, Concurrency & Edge Conditions

The implementation enforces the following risk constraints:

- Quotes must be finite, positive, and uncrossed.
- Order sizes cannot exceed configured limits or remaining inventory capacity.
- Inventory remains within the configured hard inventory limit.
- Invalid market inputs and simulation parameters are rejected.
- Each simulation uses independent seeded random streams.
- Replaying identical inputs and seeds reproduces the same outcomes.

The simulator processes events serially. Independent simulation runs can be parallelized, while shared account or order-book operations would require explicit synchronization and event ordering.

The test suite covers inventory boundaries, tick alignment, toxic flow, price jumps, deterministic replay, malformed inputs, and accounting behavior.

**Local test execution:**

```bash
python -m unittest discover -s tests -v
```

**Verification result:** All 14 tests passed successfully.

## 6. Empirical Benchmarks & Performance

The supplied development benchmark was conducted on Python 3.12.10, Windows, and an Intel Core Ultra 5 125U processor.

For five trials per scenario with 20,000 events per trial and base seed 7, the reported results were:

| Metric | Result |
|---|---:|
| Mean portfolio PnL | 928.65 |
| Static baseline PnL | -351.56 |
| Mean paired delta | +1,280.20 |
| 95% confidence interval | [1,157.9, 1,402.5] |
| Positive trials | 5/5 |

An independent holdout evaluation using base seed 23 and 10,000 events per scenario reported:

- Mean paired delta: +725.67
- 95% confidence interval: [625.0, 826.3]
- Positive trials: 5/5

The calm-regime confidence interval includes zero in both evaluations.

### Local Execution Verification

The project was also executed locally using:

```bash
python run.py --steps 20000 --seed 7 --trials 5 --json results.json
```

The observed results were:

| Metric | Local Result |
|---|---:|
| Mean portfolio PnL | 928.645 |
| Static baseline PnL | -351.558 |
| Mean paired delta | +1,280.202 |
| 95% confidence interval | [1,157.9, 1,402.5] |
| Positive trials | 100% |
| Worst drawdown | 405.085 |
| Throughput | 19,245 events/sec |

The generated `results.json` file contains the detailed local evaluation report.

The confidence intervals represent variation across sampled seeds and do not establish live-market profitability. Sharpe is horizon-scaled and not annualized. Throughput varies depending on host load.

All performance figures are from synthetic simulations rather than actual financial markets.

## 7. Trade-Offs & Scalability Limits

The implementation prioritizes deterministic execution, transparency, and auditability over parallel execution within an individual simulation.

Rolling market-state calculations and online