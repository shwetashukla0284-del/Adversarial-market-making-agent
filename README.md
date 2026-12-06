# 📈 Adversarial Market-Making Agent

**Problem 3 — Yubi Market-Making Challenge**

## 🚀 Live Project Demo

**[Click here to open the live application](https://adversarial-market-making-agent-53lfyzd6n9dmxpvt4kswrp.streamlit.app/)**

**GitHub Repository:** [Adversarial Market-Making Agent](https://github.com/shwetashukla0284-del/Adversarial-market-making-agent)

---

## 1. Project Overview

The Adversarial Market-Making Agent is a reproducible Python-based market-making strategy and synthetic exchange designed to stress-test spread capture, inventory risk, and adverse selection under different market conditions.

The project implements an adaptive market-making strategy that dynamically adjusts bid and ask quotes based on inventory exposure, market volatility, and observable order-flow imbalance.

It includes a synthetic exchange environment, a command-line evaluation interface, and an interactive Streamlit dashboard for visualizing simulation performance.

This is a research simulation. It does not connect to a broker, place live orders, or claim that simulated returns predict real-market performance.

## 2. Problem Statement

Design an adversarial market-making agent that continuously quotes both sides of a market while:

- Capturing bid-ask spread.
- Managing inventory exposure.
- Adapting to changing market volatility.
- Responding to informed and toxic order flow.
- Maintaining deterministic and reproducible execution.
- Enforcing strict inventory and risk constraints.

The strategy is evaluated across four synthetic market regimes: calm, volatile, toxic-trend, and reversal.

## 3. Key Features

- **Adaptive Market Making:** Dynamically adjusts reservation prices and bid-ask spreads.
- **Inventory Management:** Controls inventory exposure through adaptive quoting budgets.
- **Volatility Adaptation:** Widens spreads and reduces exposure under volatile conditions.
- **Adverse Selection Protection:** Uses observable order-flow imbalance to adjust quotes.
- **Synthetic Exchange:** Simulates price movements, customer orders, fills, and market regimes.
- **Performance Evaluation:** Calculates PnL, Sharpe ratio, drawdown, and paired performance differences.
- **Reproducibility:** Uses independent seeded random streams for deterministic simulation.
- **Interactive Dashboard:** Provides simulation controls, performance metrics, scenario comparisons, and downloadable JSON reports.
- **Automated Testing:** Includes tests for strategy behavior, risk constraints, and simulation correctness.

## 4. Interactive Dashboard

The project includes a web-based dashboard built using Streamlit.

The dashboard allows users to:

1. Configure the number of events per scenario.
2. Select the number of independent trials.
3. Set the random seed.
4. Execute the market-making simulation.
5. View overall strategy performance.
6. Compare adaptive and static-spread strategies.
7. Analyze scenario-wise PnL and risk metrics.
8. Download the complete simulation report in JSON format.

**Access the application:**

[https://adversarial-market-making-agent-53lfyzd6n9dmxpvt4kswrp.streamlit.app/](https://adversarial-market-making-agent-53lfyzd6n9dmxpvt4kswrp.streamlit.app/)

## 5. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12+ |
| Simulation Engine | Python Standard Library |
| Strategy Implementation | Python |
| Web Dashboard | Streamlit |
| Data Presentation | Pandas |
| Testing | Python unittest |
| Containerization | Docker |
| Version Control | Git and GitHub |
| Deployment | Streamlit Community Cloud |

The core simulation uses Python's standard library without external runtime dependencies. The optional web dashboard uses Streamlit and Pandas.

## 6. System Architecture

The simulation follows a deterministic, single-threaded event-driven architecture.

### Execution Flow

1. Independent seeded random streams generate price changes, customer sides, fill decisions, and fill sizes.
2. The synthetic exchange generates market movements using drift, mean reversion, Gaussian noise, and optional jumps.
3. The strategy receives observable market information, including current mid-price, trailing realized volatility, and signed order-flow imbalance.
4. Inventory and order-flow signals adjust the reservation price.
5. Volatility and absolute flow imbalance dynamically adjust the bid-ask spread.
6. Quotes are rounded to the configured tick size and order sizes are constrained by inventory capacity.
7. Synthetic customer orders execute against displayed quotes based on price-sensitive fill probabilities.
8. Cash, inventory, and marked-to-market equity are updated.
9. Performance metrics and reproducible reports are generated.

### Strategy Equations

For mid-price \(m\), inventory \(q\), observed signed flow imbalance \(I\), and trailing absolute-return volatility \(\sigma\):

**Reservation Price**

\[
r=m-\alpha q+\beta I\sigma
\]

**Half-Spread**

\[
h=h_0+\lambda\sigma+\eta|I|
\]

**Bid and Ask Prices**

\[
b=\lfloor(r-h)/\tau\rfloor\tau
\]

\[
a=\lceil(r+h)/\tau\rceil\tau
\]

where \(\tau\) represents the configured tick size.

Positive inventory lowers the reservation price to encourage selling. Volatility and toxic order flow increase the spread and reduce permitted inventory exposure.

## 7. Performance Benchmarks

The supplied development benchmark was conducted using Python 3.12.10 on Windows with an Intel Core Ultra 5 125U processor.

### Default Evaluation

Five independent trials per scenario, with 20,000 events per scenario and base seed 7.

| Metric | Result |
|---|---:|
| Mean Portfolio PnL | 928.65 |
| Static Baseline PnL | -351.56 |
| Mean Paired Delta | +1,280.20 |
| 95% Confidence Interval | [1,157.9, 1,402.5] |
| Positive Trials | 5/5 |

### Independent Holdout Evaluation

Base seed 23, with 10,000 events per scenario.

| Metric | Result |
|---|---:|
| Mean Paired Delta | +725.67 |
| 95% Confidence Interval | [625.0, 826.3] |
| Positive Trials | 5/5 |

The calm-regime confidence interval includes zero in both evaluations.

### Local Execution Results

The project was independently executed locally using the default evaluation settings.

| Metric | Observed Result |
|---|---:|
| Mean Portfolio PnL | 928.645 |
| Static Baseline PnL | -351.558 |
| Mean Paired Delta | +1,280.202 |
| 95% Confidence Interval | [1,157.9, 1,402.5] |
| Positive Trial Rate | 100% |
| Worst Drawdown | 405.085 |
| Throughput | 19,245 events/sec |

These results are generated from synthetic simulations. They are not evidence of live-market profitability.

The confidence intervals describe sampled-seed variation and do not establish performance on actual financial markets. Sharpe is horizon-scaled and not annualized.

## 8. Project Structure

```text
yubi-challenge-submission/
│
├── .github/
│   └── workflows/
│
├── src/
│   └── yubi_mm/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── models.py
│       ├── simulation.py
│       └── strategy.py
│
├── tests/
│   └── test_engine.py
│
├── app.py
├── run.py
├── requirements.txt
├── pyproject.toml
├── Dockerfile
├── benchmark.json
├── holdout-benchmark.json
├── results.json
├── README.md
├── SUBMISSION.md
└── .gitignore
```

## 9. Installation and Execution

### Requirements

- Python 3.12 or later.
- Git.
- Internet connection for installing optional dashboard dependencies.

### Run the Core Simulation

Clone the repository:

```bash
git clone https://github.com/shwetashukla0284-del/Adversarial-market-making-agent.git
```

Navigate into the project:

```bash
cd Adversarial-market-making-agent
```

Run the simulation:

```bash
python run.py --steps 20000 --seed 7 --trials 5
```

### Generate a JSON Report

```bash
python run.py --steps 20000 --seed 7 --trials 5 --json results.json
```

### Run Automated Tests

```bash
python -m unittest discover -s tests -v
```

**Local verification:** All 14 automated tests passed.

### Run the Interactive Dashboard

Install the dashboard dependencies:

```bash
python -m pip install -r requirements.txt
```

Start the application:

```bash
python -m streamlit run app.py
```

The dashboard will be available locally at:

```text
http://localhost:8501
```

## 10. Docker Execution

Build the Docker image:

```bash
docker build -t yubi-market-maker .
```

Run the simulation:

```bash
docker run --rm yubi-market-maker
```

Run the tests inside Docker:

```bash
docker run --rm --entrypoint python yubi-market-maker -m unittest discover -s /app/tests -v
```

Docker runs the core command-line simulation without requiring additional package installation.

## 11. Risk Invariants and Limitations

The implementation enforces the following constraints:

- Quotes must be finite, positive, and uncrossed.
- Bid and ask sizes cannot exceed configured limits.
- Inventory remains within the configured hard inventory limit.
- Invalid market states and simulation parameters are rejected.
- Identical seeds and inputs reproduce the same simulation outcomes.
- Independent simulation runs use separate random streams.

The simulator processes events serially. Independent runs can be parallelized, while shared accounts and order books would require explicit synchronization.

Synthetic market regimes are stress scenarios rather than historical market calibrations.

## 12. Future Improvements

Potential extensions include:

- Additional adversarial market regimes.
- More advanced inventory optimization.
- Sensitivity analysis for strategy parameters.
- Expanded visualization and performance reporting.
- Parallel execution of independent simulation trials.
- Additional execution models and stress-testing scenarios.

## 13. Submission Information

**Candidate:** Shweta Shukla  
**Institution:** Vellore Institute of Technology (VIT)  
**Roll Number:** 23BCT0107

**GitHub Repository:**  
https://github.com/shwetashukla0284-del/Adversarial-market-making-agent

**Live Application:**  
https://adversarial-market-making-agent-53lfyzd6n9dmxpvt4kswrp.streamlit.app/

**Submission Documentation:** [SUBMISSION.md](SUBMISSION.md)

---

**Disclaimer:** This project is an educational research simulation. It does not connect to live financial markets, execute real trades, or provide financial advice. Synthetic performance metrics should not be interpreted as predictions of real-world trading performance.
