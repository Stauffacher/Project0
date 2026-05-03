import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from utils.gbm import TRADING_DAYS_PER_YEAR

from chart_data import ChartDataError, csv_path_for_ticker, load_historical_csv, load_historical_upload
from fmp_historical import FMPHistoricalError, fetch_historical_prices, load_api_key, save_historical_csv

st.set_page_config(page_title="Stock Price Chart", layout="wide")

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
csv_path = csv_path_for_ticker(ticker)

st.title("Stock Price Chart")
st.caption(f"Symbol **{ticker.upper()}** — data from `data/` CSV, FMP fetch, or upload.")

use_upload = st.checkbox("Use uploaded CSV", value=False)
uploaded = None
if use_upload:
    uploaded = st.file_uploader("Historical prices CSV", type=["csv"])

df_chart = None
try:
    if use_upload:
        if uploaded is None:
            st.info("Upload a CSV with a **date** column and price columns (e.g. **close**).")
        else:
            df_chart = load_historical_upload(uploaded)
    elif not csv_path.is_file():
        st.warning(
            f"No CSV for **{ticker.upper()}** yet. Expected file:\n\n`{csv_path}`\n\n"
            "The chart page does not create this file by itself until you either fetch from FMP "
            "below or use **Import historical data** on **Overview**."
        )
        try:
            load_api_key()
            _fmp_ok = True
        except FMPHistoricalError:
            _fmp_ok = False
        if _fmp_ok:
            if st.button("Fetch historical prices from FMP (create CSV)", type="primary"):
                try:
                    with st.spinner("Fetching from Financial Modeling Prep…"):
                        _df_fmp = fetch_historical_prices(ticker)
                        save_historical_csv(_df_fmp, ticker)
                    st.success(f"Saved **{csv_path.name}**. Loading chart…")
                    st.rerun()
                except FMPHistoricalError as e:
                    st.error(str(e))
        else:
            st.info("Set **FMP_API_KEY** in `.env` to fetch here, or enable **Use uploaded CSV**.")
    else:
        df_chart = load_historical_csv(csv_path)
except ChartDataError as e:
    st.warning(str(e))

if df_chart is not None:
    df_full = df_chart.copy()
    df_full["date"] = pd.to_datetime(df_full["date"], errors="coerce")
    df_full = df_full.dropna(subset=["date"]).sort_values("date")

    display_years = st.selectbox(
        "Historical period to display",
        options=[1, 2, 3, 4, 5],
        index=1,
        help="Uses the most recent trading days: about 252 sessions per calendar year.",
        format_func=lambda y: f"{y} year" if y == 1 else f"{y} years",
        width=140,
    )
    target_sessions = display_years * TRADING_DAYS_PER_YEAR
    n_win = min(target_sessions, len(df_full))
    df_plot = df_full.iloc[-n_win:].copy()
    if n_win < target_sessions:
        st.caption(
            f"Showing **{n_win}** most recent trading days "
            f"(CSV has less than **{display_years}** full year(s) × 252)."
        )
    else:
        st.caption(
            f"Showing **~{display_years} year(s)** of trading days "
            f"(last **{n_win}** sessions)."
        )

    preview = st.checkbox("Preview data (first rows)", value=False)
    if preview:
        st.dataframe(df_plot.head(10), use_container_width=True)

    st.caption("Series to plot")
    has_adj = "adjClose" in df_plot.columns
    series_cols = st.columns(5 if has_adj else 4)
    with series_cols[0]:
        sel_close = st.checkbox("Close", value=True, key="spc_close")
    with series_cols[1]:
        sel_open = st.checkbox("Open", value=False, key="spc_open")
    with series_cols[2]:
        sel_high = st.checkbox("High", value=False, key="spc_high")
    with series_cols[3]:
        sel_low = st.checkbox("Low", value=False, key="spc_low")
    sel_adj = False
    if has_adj:
        with series_cols[4]:
            sel_adj = st.checkbox("Adj. close", value=False, key="spc_adj")

    series_map: list[tuple[str, str]] = []
    if sel_close and "close" in df_plot.columns:
        series_map.append(("close", "Close"))
    if sel_open and "open" in df_plot.columns:
        series_map.append(("open", "Open"))
    if sel_high and "high" in df_plot.columns:
        series_map.append(("high", "High"))
    if sel_low and "low" in df_plot.columns:
        series_map.append(("low", "Low"))
    if sel_adj and "adjClose" in df_plot.columns:
        series_map.append(("adjClose", "Adj. close"))

    if sel_close and "close" not in df_plot.columns:
        st.warning(
            "This CSV has no **close** column. Export again or select other series if available."
        )

    if not series_map:
        st.info("Select at least one series that exists in the CSV.")
    else:
        fig, ax = plt.subplots(figsize=(11, 4.5))
        for col, label in series_map:
            ax.plot(df_plot["date"], df_plot[col], label=label, linewidth=1.2)
        ax.set_xlabel("Date")
        ax.set_ylabel("Price")
        ax.set_title(
            f"{ticker.upper()} — historical prices "
            f"({display_years}y window, {n_win} sessions)"
        )
        ax.legend(loc="best")
        ax.xaxis.set_major_locator(mdates.MonthLocator(interval=6))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%B %Y"))
        fig.autofmt_xdate()
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
