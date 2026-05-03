# Plan: Financial Modeling Prep (FMP) Historical Prices + UI Export

This document breaks down introducing the feature described in [StockPriceAPI.md](StockPriceAPI.md) into FinSight: a reusable FMP fetcher and an overview-page action to export historical prices to CSV.

## Goals

- Fetch daily historical prices from FMP `GET /api/v3/historical-price-full/{ticker}`.
- **Default range:** historical data over the **last five years** (inclusive of the most recent trading day). When `from_date` / `to_date` are omitted, compute `from_date` as five calendar years before `to_date`, and `to_date` as “today” in UTC (or local date — pick one convention and use it consistently).
- Read `FMP_API_KEY` from `.env` (already expected in project docs).
- Optional `from_date` / `to_date` query parameters when calling the API (override the five-year default when both or the relevant bound are supplied).
- Persist results as `{ticker}_historical_prices.csv`, sorted ascending by date.
- On **Overview**, place an **Import historical data** control to the right of the ticker context (near the title row) that runs the fetch and writes the CSV.

## Prerequisites

1. **FMP account and API key** — ensure `FMP_API_KEY` is set in `.env` (do not commit real keys; `.gitignore` should cover `.env`).
2. **Dependencies** — add `requests` and `python-dotenv` to `requirements.txt` (pandas is already listed).

## Phase 1 — Core library module

**New file (recommended):** `fmp_historical.py` (or `services/fmp_historical.py` if you later split services).

| Step | Task |
|------|------|
| 1.1 | Define a small constant for the FMP base URL (`https://financialmodelingprep.com`). |
| 1.2 | Implement `load_api_key()` using `python-dotenv` (`load_dotenv`) reading `FMP_API_KEY`; raise a clear error if missing. |
| 1.3 | Implement `fetch_historical_prices(ticker, api_key=None, from_date=None, to_date=None)` using `requests.get` with query params `apikey`, and optionally `from` / `to` per FMP docs (verify parameter names against current FMP documentation). **Default:** if dates are omitted, set the request window to the **last five years** (e.g. `to_date` = today, `from_date` = today minus five years), formatted as `YYYY-MM-DD`. |
| 1.4 | Parse JSON: extract the historical series (FMP wraps data under a symbol key — handle the documented response shape). |
| 1.5 | Build a `pandas.DataFrame`, ensure a date column exists, sort ascending by date, select or rename columns as needed (focus on daily close as per spec; include open/high/low/volume if returned and useful). |
| 1.6 | Implement `save_historical_csv(df, ticker, output_dir="data")`: create `output_dir` if missing (bonus), write `{ticker}_historical_prices.csv` with stable column order. |
| 1.7 | Error handling: non-2xx → log/raise with status and body snippet; JSON decode errors; empty `historical` list; network/timeouts (`requests` exceptions). |
| 1.8 | Logging: use `logging` module at INFO for success path, WARNING/ERROR for failures (prefer over bare `print` in library code; CLI can configure level). |
| 1.9 | **Bonus:** `fetch_and_save_many(tickers: list[str], ...)` looping with per-ticker error isolation so one bad symbol does not block others. |
| 1.10 | **Bonus:** thin retry wrapper (e.g. 3 attempts, exponential backoff) for 429/5xx only. |

## Phase 2 — Optional CLI entry point

| Step | Task |
|------|------|
| 2.1 | Add `if __name__ == "__main__":` block or `scripts/fetch_fmp_history.py` accepting `--ticker`, optional `--from`, `--to`, `--out-dir`. When `--from` / `--to` are omitted, use the same **five-year** default as the library. |
| 2.2 | Document example usage in module docstring or StockPriceAPI-style block at bottom of the module. |

## Phase 3 — Streamlit integration (Overview)

**File:** `pages/overview.py`

| Step | Task |
|------|------|
| 3.1 | After ticker and `info` are available (post successful `yf.Ticker` load), replace the single `st.title(...)` row with a layout: e.g. `st.columns([3, 1])` — left: title + sector line; right: **Import historical data** `st.button`. |
| 3.2 | On button click: call into `fmp_historical` (e.g. `fetch_historical_prices` + `save_historical_csv`) with the **default five-year** window unless you add later UI for custom ranges. Use `st.spinner` during the request; `st.success` / `st.error` with path to saved file or error message. |
| 3.3 | Guardrails: if `FMP_API_KEY` is missing, show `st.warning` and skip the network call (or disable button with caption). |
| 3.4 | Reruns: Streamlit reruns the whole script on interaction — ensure idempotent CSV overwrite or ask user preference later; for v1, overwriting is acceptable. |

## Phase 4 — Configuration and project hygiene

| Step | Task |
|------|------|
| 4.1 | Add `data/` (or chosen output folder) to `.gitignore` if CSV exports should not be committed. |
| 4.2 | Update [CLAUDE.md](CLAUDE.md) briefly: FMP module, env var, overview button behavior. |

## Phase 5 — Verification

| Step | Task |
|------|------|
| 5.1 | Manual: run module/CLI with a known ticker (e.g. `AAPL`), inspect CSV dates ascending and non-empty; **first row ≈ five years before last row** (allowing for weekends/holidays — roughly 1,200–1,300 trading days, not 1,825 daily rows). |
| 5.2 | Manual: invalid ticker / wrong key — UI shows friendly error, no uncaught traceback. |
| 5.3 | Manual: click **Import historical data** on overview with valid key — file appears under output directory. |

## Risks and notes

- **FMP plan limits** — free tier may cap symbols or history length; a full **five-year** daily series may be truncated on some plans; surface HTTP 402/403/429 in messages and consider warning when the earliest returned date is after the requested `from_date`.
- **Ticker format** — FMP may use different suffixes than Yahoo (e.g. exchange); use the same symbol as session ticker for v1; document limitations if mismatches occur.
- **Secrets** — never log the API key; redact URLs if logging full request URLs with `apikey`.

## Suggested order of implementation

1. Phase 1 (module + tests/manual script).  
2. Phase 3 (UI wired to module).  
3. Phase 2 (CLI if still desired).  
4. Phase 4–5 (gitignore, docs, verification).

---

*Generated from requirements in StockPriceAPI.md.*
