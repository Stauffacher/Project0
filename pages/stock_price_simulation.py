"""Monte Carlo stock price simulation (Geometric Brownian Motion)."""

from __future__ import annotations

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from chart_data import ChartDataError, csv_path_for_ticker, load_historical_csv, load_historical_upload
from utils.gbm import (
    TRADING_DAYS_PER_YEAR,
    estimate_gbm_params,
    simulation_summary,
    simulate_gbm_paths,
)

st.set_page_config(page_title="Stock Price Simulation", layout="wide")

nav1, nav2, _ = st.columns([1, 1, 4])
with nav1:
    if st.button("🏠 Home"):
        st.session_state.clear()
        st.switch_page("app.py")
with nav2:
    if st.button("← Overview"):
        st.switch_page("pages/overview.py")

if "ticker" not in st.session_state:
    st.error("No stock selected. Use **Home** to search, then **Overview**.")
    st.stop()

ticker = st.session_state["ticker"]

st.title("Stock Price Simulation")
st.caption(
    f"Symbol **{ticker.upper()}** — GBM Monte Carlo from historical closes (CSV)."
)


def _pick_price_column(df: pd.DataFrame) -> pd.Series:
    mapping = {str(c).strip().lower().replace(" ", ""): c for c in df.columns}
    for key in ("adjclose", "adj_close", "close"):
        if key in mapping:
            return pd.to_numeric(df[mapping[key]], errors="coerce")
    raise ValueError(
        "No **close** or **adj close** column found. "
        f"Columns: {list(df.columns)}"
    )


def _load_frame(use_upload: bool, uploaded) -> pd.DataFrame:
    if use_upload:
        if uploaded is None:
            raise ChartDataError("Upload a CSV or disable **Use uploaded CSV**.")
        return load_historical_upload(uploaded)
    return load_historical_csv(csv_path_for_ticker(ticker))


use_upload = st.checkbox("Use uploaded CSV", value=False, key="sim_use_upload")
uploaded = st.file_uploader("Historical prices CSV", type=["csv"], key="sim_upload")

try:
    df_hist = _load_frame(use_upload, uploaded if use_upload else None)
except ChartDataError as e:
    st.warning(str(e))
    df_hist = None

if df_hist is not None:
    try:
        prices = _pick_price_column(df_hist)
        dates = pd.to_datetime(df_hist["date"], errors="coerce")
        mask = dates.notna() & prices.notna()
        df_clean = pd.DataFrame({"date": dates[mask], "price": prices[mask]}).sort_values(
            "date"
        )
        df_clean = df_clean.drop_duplicates(subset=["date"], keep="last")
        close_arr = df_clean["price"].to_numpy()
    except ValueError as e:
        st.error(str(e))
        close_arr = None
else:
    close_arr = None

n_simulations = st.selectbox(
    "Number of simulations",
    [100, 500, 1000, 5000, 10000],
    index=2,
)
years = st.selectbox(
    "Simulation horizon (years)",
    [1, 2, 3, 4, 5],
    index=0,
)
max_plot_paths = st.slider(
    "Paths to draw (for speed)",
    min_value=10,
    max_value=200,
    value=100,
    step=10,
)
show_bands = st.checkbox("Show 5th–95th percentile band", value=True)
show_hist = st.checkbox("Histogram of final simulated prices", value=True)
use_seed = st.checkbox("Fixed random seed (reproducible)", value=True)
seed = st.number_input("Seed", min_value=0, value=42, step=1) if use_seed else None

run_simulation = st.button("Run simulation", type="primary")

if run_simulation and close_arr is not None:
    try:
        params = estimate_gbm_params(close_arr)
    except ValueError as e:
        st.error(str(e))
        st.stop()

    with st.expander("Model assumptions", expanded=False):
        st.write(
            f"**Drift (μ), annual:** {params.mu_annual * 100:.2f}% (per year, from log returns × 252)"
        )
        st.write(
            f"**Volatility (σ), annual:** {params.sigma_annual * 100:.2f}% (per year, σ_daily × √252)"
        )
        st.write(f"**Initial price S₀** (last close in sample): {params.s0:.4f}")
        st.write(f"**Log returns used:** {params.n_returns}")
        st.write("**Time step Δt:** 1/252 (daily)")
        st.write("**Model:** Geometric Brownian Motion")
        st.write("**Random shocks:** ε ~ N(0,1)")

    rng = np.random.default_rng(int(seed) if seed is not None else None)
    paths = simulate_gbm_paths(
        params.s0,
        params.mu_annual,
        params.sigma_annual,
        years,
        n_simulations,
        rng=rng,
    )
    summ = simulation_summary(paths)
    steps = paths.shape[0]

    two_y_days = 2 * TRADING_DAYS_PER_YEAR
    n_hist = min(two_y_days, len(df_clean))
    hist_prices = df_clean["price"].iloc[-n_hist:].to_numpy(dtype=float)
    _hd = pd.to_datetime(df_clean["date"].iloc[-n_hist:])
    if hasattr(_hd, "dt") and _hd.dt.tz is not None:
        _hd = _hd.dt.tz_convert("UTC").dt.tz_localize(None)
    hist_dates = pd.DatetimeIndex(_hd).normalize()
    last_hist_ts = hist_dates[-1]
    sim_dates = pd.bdate_range(start=last_hist_ts, periods=steps, freq="B")

    st.subheader("Simulated paths")
    if n_hist < two_y_days:
        st.caption(
            f"Historical segment: **{n_hist}** trading days (CSV shorter than 2 years × 252)."
        )
    n_draw = min(max_plot_paths, n_simulations)
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.plot(
        hist_dates,
        hist_prices,
        color="dimgray",
        linewidth=2.0,
        label=f"Historical (last {n_hist} sessions)",
    )
    if show_bands:
        ax.fill_between(
            sim_dates,
            summ["p05"],
            summ["p95"],
            alpha=0.25,
            label="5th–95th percentile",
        )
    for i in range(n_draw):
        ax.plot(sim_dates, paths[:, i], color="C0", alpha=0.08, linewidth=0.8)
    ax.plot(sim_dates, summ["mean"], color="black", linewidth=2.0, label="Mean path")
    ax.set_xlabel("Date")
    ax.set_ylabel("Price")
    ax.set_title(
        f"{ticker.upper()} — ~2y history + GBM ({n_simulations} paths, {years}y ahead)"
    )
    ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%B %Y"))
    fig.autofmt_xdate()
    ax.legend(loc="upper left")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

    if show_hist:
        mean_final = float(np.mean(summ["final"]))
        st.subheader("Distribution of final prices")
        st.caption(
            f"Average simulated price at horizon: **{mean_final:.2f}** "
            f"(mean of all {n_simulations} terminal prices)."
        )
        fig2, ax2 = plt.subplots(figsize=(8, 3.5))
        ax2.hist(summ["final"], bins=50, color="steelblue", edgecolor="white", alpha=0.85)
        ax2.axvline(params.s0, color="red", linestyle="--", label=f"S₀ = {params.s0:.2f}")
        ax2.axvline(
            mean_final,
            color="darkgreen",
            linestyle="-",
            linewidth=2,
            label=f"Mean (sim.) = {mean_final:.2f}",
        )
        ax2.set_xlabel("Price at horizon")
        ax2.set_ylabel("Count")
        ax2.legend()
        fig2.tight_layout()
        st.pyplot(fig2)
        plt.close(fig2)

elif run_simulation and close_arr is None:
    st.info("Load historical data first (**Import historical data** on Overview) or upload a CSV.")
