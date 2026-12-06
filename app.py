
import sys
from pathlib import Path

import streamlit as st
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent / "src"))

from yubi_mm.simulation import run_benchmark

st.set_page_config(
    page_title="Yubi Market Maker",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Adversarial Market-Making Agent")
st.caption("Synthetic Exchange | Quantitative Strategy Evaluation")

st.markdown("""
Evaluate an adaptive market-making strategy under four synthetic
market regimes. Compare its performance against a static-spread baseline.
""")

st.sidebar.header("Simulation Configuration")

steps = st.sidebar.selectbox(
    "Events per scenario",
    [5000, 10000, 20000],
    index=2
)

trials = st.sidebar.selectbox(
    "Number of trials",
    [1, 3, 5],
    index=2
)

seed = st.sidebar.number_input(
    "Random seed",
    min_value=0,
    value=7
)

if st.button("🚀 Run Simulation", type="primary"):
    with st.spinner("Running market simulation..."):
        report = run_benchmark(
            steps=steps,
            seed=int(seed),
            trials=trials
        )

    st.session_state["report"] = report

if "report" in st.session_state:
    report = st.session_state["report"]
    aggregate = report["aggregate"]

    st.success("Simulation completed successfully!")

    st.subheader("Overall Performance")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Adaptive PnL",
        f"{aggregate['mean_portfolio_pnl']:.2f}"
    )

    c2.metric(
        "Static Baseline PnL",
        f"{aggregate['mean_baseline_portfolio_pnl']:.2f}"
    )

    c3.metric(
        "Paired PnL Delta",
        f"{aggregate['pnl_delta_vs_static_mean']:.2f}"
    )

    c4.metric(
        "Positive Trial Rate",
        f"{aggregate['adaptive_win_rate']:.0%}"
    )

    st.subheader("Scenario-wise Performance")

    df = pd.DataFrame(report["scenario_summaries"])

    display_columns = [
        "scenario",
        "adaptive_pnl_mean",
        "baseline_pnl_mean",
        "paired_delta_mean",
        "adaptive_sharpe_mean",
        "adaptive_worst_drawdown",
        "adaptive_mean_fills"
    ]

    st.dataframe(
        df[display_columns],
        use_container_width=True,
        hide_index=True
    )

    st.subheader("PnL Comparison")

    chart_df = df.set_index("scenario")[
        ["adaptive_pnl_mean", "baseline_pnl_mean"]
    ]

    st.bar_chart(chart_df)

    st.subheader("Risk Analysis")

    r1, r2, r3 = st.columns(3)

    r1.metric(
        "Worst Drawdown",
        f"{aggregate['worst_max_drawdown']:.2f}"
    )

    r2.metric(
        "Maximum Inventory",
        str(aggregate["max_observed_inventory"])
    )

    r3.metric(
        "Throughput",
        f"{aggregate['throughput_steps_per_second']:.0f} events/sec"
    )

    st.subheader("Detailed Results")

    st.json(report["aggregate"])

    st.download_button(
        "📥 Download Full JSON Report",
        data=__import__("json").dumps(report, indent=2),
        file_name="market_making_results.json",
        mime="application/json"
    )

else:
    st.info("Configure the simulation and click Run Simulation.")

st.divider()

st.caption(
    "Research simulation only. No live trading or broker connectivity. "
    "Synthetic returns do not predict real-market performance."
)
