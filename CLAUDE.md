# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

FinSight is a Streamlit-based stock valuation tool that allows users to search for stocks and view financial metrics. The app fetches real-time data from Yahoo Finance using the yfinance library.

## Core Architecture

The application follows Streamlit's multi-page app structure:

- **app.py**: Main entry point with stock search functionality. Uses `yf.Search()` to find stocks, stores search results in `st.session_state["options"]`, and navigates to overview page via `st.switch_page()`.

- **pages/overview.py**: Stock details page displaying financial metrics. Expects `st.session_state["ticker"]` to be set before rendering. Shows company info, key metrics (price, market cap, P/E, revenue, EPS, dividend yield), and business summary. Includes **Import historical data** (FMP): fetches ~5 months of daily prices via `fmp_historical` and writes `data/{TICKER}_historical_prices.csv`. Links to **Stock Price Chart** and **Stock Price Simulation** via `st.page_link`.

- **pages/Stock_Price_Chart.py**: Matplotlib time-series chart from `data/{TICKER}_historical_prices.csv` or an optional CSV upload; requires `st.session_state["ticker"]`.

- **pages/stock_price_simulation.py**: Monte Carlo **Geometric Brownian Motion** simulation (NumPy-vectorized): estimates μ, σ from log returns on CSV closes, runs paths, plots sample paths with optional percentile band and histogram of terminal prices.

- **fmp_historical.py**: Financial Modeling Prep client for stable `historical-price-eod/full` (`/stable/...`); reads `FMP_API_KEY` from `.env`. Exposes `default_historical_csv_path(ticker)` for the on-disk export path.

- **chart_data.py**: Loads and validates historical CSVs (`load_historical_csv`, `load_historical_upload`) for the Stock Price Chart page.

- **stock_helpers.py**: Optional helpers for yfinance search / `stock.info` (replaces root `utils.py` so the **`utils/`** package can exist).

- **utils/gbm.py**: GBM parameter estimation (`estimate_gbm_params`) and vectorized path simulation (`simulate_gbm_paths`).

## Session State Management

The app relies heavily on Streamlit's session state for navigation:
- `st.session_state["options"]`: Dictionary mapping display names to ticker symbols after search
- `st.session_state["ticker"]`: Currently selected ticker symbol, required by overview, Stock Price Chart, and Stock Price Simulation pages
- Navigation between pages uses `st.switch_page()` and `st.session_state.clear()` for reset

## Development Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
streamlit run app.py

# The app will open at http://localhost:8501
```

## Dependencies

- **streamlit**: Web framework for the UI
- **yfinance**: Yahoo Finance API wrapper for stock data
- **pandas** / **numpy**: Data manipulation and GBM Monte Carlo
- **requests** / **python-dotenv**: FMP API calls and `.env` loading for `fmp_historical`
- **matplotlib**: Charts on Stock Price Chart and Stock Price Simulation pages

## Key Considerations

- Overview metrics use Yahoo Finance (yfinance) in real time; optional FMP export writes CSVs under `data/` (not committed; see `.gitignore`)
- Error handling exists for search failures and data loading issues
- The overview page validates that a ticker exists in session state before rendering
- Page config is set in app.py, overview, Stock Price Chart, and Stock Price Simulation (`layout="wide"`)
