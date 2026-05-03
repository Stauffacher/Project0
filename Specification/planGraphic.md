# Plan: Stock price chart from CSV (checkbox-driven UI)

This plan implements the behavior described in [data/StockGraphic.md](data/StockGraphic.md) inside **FinSight**, using **tickboxes (checkboxes)** instead of a single **Show Graphic** button. No implementation yet—design only.

## Goals (from StockGraphic.md, adapted)

- Load historical prices from a **CSV** (pandas), parse `date` as datetime, sort ascending.
- Plot a **time series**: **date** on the X-axis; **price** series on the Y-axis.
- UI is **Streamlit**; chart should be readable (prefer **matplotlib** for axis labels and multi-series control, or **Altair** / **Plotly** if you want interactivity without matplotlib).
- Handle **missing file**, **empty CSV**, and **missing required columns** with clear messages.

## Checkbox UX (replacement for “Show Graphic” button)

The original spec uses a button that reveals the chart only on click. With checkboxes:

1. **Primary: “Show price chart”** (`st.checkbox`, default off)  
   - When **checked**, render the chart (and any dependent UI such as preview).  
   - When **unchecked**, hide the chart block entirely (same intent as “only show after explicit user action,” but persistent across reruns until unchecked).

2. **Secondary (recommended): “Series to plot”** — one checkbox per series so users can combine lines without extra controls:  
   - **Close** (default **on** when chart is enabled—matches StockGraphic.md’s main requirement).  
   - **Open**, **High**, **Low** (default off).  
   - **Adj. close** — only show this checkbox if column `adjClose` exists in the loaded frame (FMP export may or may not include it; your sample `MSFT_historical_prices.csv` header shows `close` but not `adjClose`; code should tolerate either shape).

   Logic: if “Show price chart” is checked but **no** series is selected, show a short `st.info` / warning instead of an empty chart.

3. **Optional / bonus alignment:**  
   - **“Preview data (first rows)”** checkbox — when checked and file is valid, show `st.dataframe` head (e.g. 10 rows) above or beside the chart.  
   - **“Use uploaded CSV”** checkbox — when checked, show `st.file_uploader` and use that file **instead of** `data/{ticker}_historical_prices.csv` for the same chart pipeline (bonus in StockGraphic.md).

## Where it lives in the app

- **Preferred:** [pages/overview.py](pages/overview.py), **below** the key metrics / divider and **above** or **below** “About,” in a dedicated section **“Stock price chart”** (or similar).  
  Rationale: the CSV is keyed by `st.session_state["ticker"]` and the same path convention as **Import historical data** (`data/{TICKER}_historical_prices.csv`).

- **Alternative:** new page `pages/chart.py` + navigation—only if overview becomes too long; not necessary for v1.

## Data pipeline (shared helper)

- Add a small module, e.g. **`chart_data.py`** (or functions in **`utils.py`**) with:
  - `load_historical_csv(path: Path) -> pd.DataFrame`  
    - Read CSV, `parse_dates` / `to_datetime` for `date`, `sort_values("date")`, validate required columns for the **minimum** plot: at least `date` and **one** of the selected price columns.
  - `default_csv_path(ticker: str) -> Path` resolving project-root `data/{sanitized_ticker}_historical_prices.csv` (reuse the same sanitization rules as [fmp_historical.py](fmp_historical.py) if exported, or document one canonical helper to avoid drift).

- **Column set:** accept CSVs with **extra** columns (`change`, `changePercent`, `symbol`, `vwap`, etc.) per real exports; only **require** columns needed for the selected series + `date`.

## Chart implementation choice

- **matplotlib** (per StockGraphic.md preference): `fig, ax = plt.subplots()`; format dates on X-axis; legend for multiple series; `st.pyplot(fig)` with `plt.close(fig)` to avoid memory leaks on reruns.  
- **Fallback:** `st.line_chart` only if you want zero matplotlib—less control over multi-series styling and date formatting.

## Error handling (explicit)

| Case | Behavior |
|------|----------|
| Default path file missing | Inform user to run **Import historical data** first; don’t crash. |
| Uploaded file missing / not CSV | Message + skip chart. |
| Empty dataframe | Warning, no chart. |
| Missing `date` | Error message listing found columns. |
| Missing `close` (and user only selected Close) | Suggest checking export or tick other series if OHLC present. |

## Session state (optional)

- Not strictly required if all state is widget-driven; optional keys like `last_chart_error` are usually unnecessary—prefer inline `st.*` messages.

## Testing checklist (manual)

1. Overview with ticker **after** CSV exists: enable **Show price chart**, only **Close** → chart appears, dates ascending.  
2. Toggle **Open** / **High** / **Low** → multiple lines, legend readable.  
3. Uncheck **Show price chart** → chart and preview (if any) disappear.  
4. No CSV yet → clear message, no traceback.  
5. Optional: upload CSV with different length → chart reflects upload when “Use uploaded CSV” is on.

## Out of scope (unless you expand later)

- Volume subplot (could be a future checkbox).  
- Intraday data.  
- Caching with `@st.cache_data`—add if CSV reads become slow.

## References

- Spec: [data/StockGraphic.md](data/StockGraphic.md)  
- Sample export shape: [data/MSFT_historical_prices.csv](data/MSFT_historical_prices.csv) (columns may include `change`, `changePercent`, `symbol`, `vwap`; `adjClose` may be absent).

---

*Plan only—implementation deferred per request.*
