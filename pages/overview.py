import streamlit as st
import yfinance as yf

from fmp_historical import FMPHistoricalError, fetch_historical_prices, load_api_key, save_historical_csv

st.set_page_config(page_title="Stock Overview", layout="wide")

# Navigation
if st.button("🏠 Home"):
    st.session_state.clear()
    st.switch_page("app.py")

# Validierung
if "ticker" not in st.session_state:
    st.error("No stock selected. Please go back.")
    st.stop()

ticker = st.session_state["ticker"]

# show value of search variable 
with st.expander("Yahoo Search API — raw quotes (last search on Home)"):
    if "search_quotes" in st.session_state:
        st.json(st.session_state["search_quotes"])
    else:
        st.caption("No search payload in session. Run a search on Home, pick a stock, then open Analyse again.")

# show value of session state
with st.expander("Session state (debug)"):
    st.write(dict(st.session_state))

# Daten holen
try:
    stock = yf.Ticker(ticker)
    info = stock.info
except Exception as e:
    st.error(f"Error loading data: {e}")
    st.stop()

with st.expander("Yahoo Ticker API — stock.info (from yf.Ticker)"):
    st.json(info)

# Titel + FMP export
try:
    load_api_key()
    _fmp_key_ok = True
except FMPHistoricalError:
    _fmp_key_ok = False

hdr_left, hdr_right = st.columns([3, 1])
with hdr_left:
    st.title(f"{info.get('longName', ticker)} ({ticker.upper()})")
    st.write(
        f"**Sector:** {info.get('sector', 'N/A')} | "
        f"**Industry:** {info.get('industry', 'N/A')}"
    )
with hdr_right:
    if not _fmp_key_ok:
        st.warning("Set **FMP_API_KEY** in `.env` to import historical data.", icon="⚠️")
    import_clicked = st.button(
        "Import historical data",
        use_container_width=True,
        disabled=not _fmp_key_ok,
        help="Fetches ~5 months of daily prices from Financial Modeling Prep and saves a CSV under `data/`.",
    )
    if import_clicked and _fmp_key_ok:
        try:
            with st.spinner("Fetching historical prices from FMP…"):
                df = fetch_historical_prices(ticker)
                out_path = save_historical_csv(df, ticker)
            st.success(f"Saved **{len(df)}** rows to `{out_path}`.")
        except FMPHistoricalError as e:
            st.error(str(e))

st.divider()

# Kennzahlen
col1, col2, col3, col4 = st.columns(4)

col1.metric("Current Price", f"${info.get('currentPrice', 'N/A')}")
col2.metric("Market Cap", f"${info.get('marketCap', 0):,}")
col3.metric("P/E Ratio", info.get('trailingPE', 'N/A'))
col4.metric("52W High", f"${info.get('fiftyTwoWeekHigh', 'N/A')}")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Revenue", f"${info.get('totalRevenue', 0):,}")
col2.metric("EPS", info.get('trailingEps', 'N/A'))
col3.metric("Dividend Yield", info.get('dividendYield', 'N/A'))
col4.metric("52W Low", f"${info.get('fiftyTwoWeekLow', 'N/A')}")

st.divider()

c_link1, c_link2 = st.columns(2)
with c_link1:
    st.page_link(
        "pages/Stock_Price_Chart.py",
        label="Open Stock Price Chart",
        icon="📈",
        help="Time series from `data/{ticker}_historical_prices.csv` or an upload.",
    )
with c_link2:
    st.page_link(
        "pages/stock_price_simulation.py",
        label="Stock Price Simulation",
        icon="🎲",
        help="Monte Carlo GBM from historical closes (CSV).",
    )

st.divider()

# Beschreibung
st.subheader("About")
st.write(info.get('longBusinessSummary', 'No description available'))