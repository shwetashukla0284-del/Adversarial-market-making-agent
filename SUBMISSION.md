
# Problem 3 — Adversarial Market-Making Agent

**Candidate Name:** Shweta Shukla  
**Institution & Roll Identifier:** VIT Vellore | 23BCT0107  
**GitHub Repository Link:** To be updated  
**Target Commit Hash:** To be updated  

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

The project provides a command-line interface (CLI) for running simulations and evaluating strategy performance.

The CLI reports:
- Per-scenario portfolio PnL.
- Paired differences against a static-spread baseline.
- 95% confidence intervals.
- Sharpe ratio.
- Worst drawdown.
- Positive-trial rate.
- Simulation throughput.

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

The implementation does not require a machine-learning framework or external runtime service.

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

**Local execution verification:**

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

Rolling market-state calculations and online performance metrics use constant memory with respect to the number of simulation events.

For larger evaluations, independent seeded scenarios can be distributed across multiple processes while preserving deterministic seed assignment.

The architecture is intentionally lightweight and avoids unnecessary external dependencies.

## 8. AI Assistance Audit Log

The project source was received from another individual. The original implementation history and any prior AI-assisted development are not independently verified.

During the local evaluation and preparation process, ChatGPT was used for guidance on:

- Understanding the project structure and execution workflow.
- Running the Python simulation.
- Generating the machine-readable JSON results.
- Executing and interpreting the automated test suite.
- Preparing the submission documentation and GitHub upload workflow.

The original strategy implementation, simulator logic, and development decisions are not claimed as independently authored by the candidate.

Any original author contributions and prior AI assistance should be credited according to the challenge's disclosure requirements.

---

## Final Verification

- [x] Python simulation executed successfully.
- [x] JSON evaluation report generated.
- [x] All 14 automated tests passed.
- [ ] GitHub repository uploaded.
- [ ] Final commit hash added.
- [ ] GitHub repository URL added.
- [ ] Deployment completed, if required by the challenge.
