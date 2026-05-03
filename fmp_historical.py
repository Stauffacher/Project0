"""
Fetch historical stock prices from Financial Modeling Prep (FMP) and export to CSV.

Uses GET ``/stable/historical-price-eod/full`` (current FMP API; legacy ``/api/v3/`` is restricted
for new keys) with query params ``symbol``, ``from``, ``to`` (YYYY-MM-DD).
Default window when dates are omitted: last five calendar months ending today (local date).

Example::

    from fmp_historical import fetch_historical_prices, save_historical_csv

    df = fetch_historical_prices("AAPL")
    save_historical_csv(df, "AAPL", output_dir="data")

CLI::

    python fmp_historical.py --ticker AAPL --out-dir data
    python fmp_historical.py --ticker AAPL --from 2020-01-01 --to 2021-12-31
"""

from __future__ import annotations

import argparse
import logging
import os
import time
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import requests
from dateutil.relativedelta import relativedelta
from dotenv import load_dotenv

FMP_STABLE_BASE_URL = "https://financialmodelingprep.com/stable"
HISTORICAL_EOD_FULL = "historical-price-eod/full"
DEFAULT_MONTHS = 60
REQUEST_TIMEOUT = 60
MAX_RETRIES = 3
RETRY_BACKOFF_BASE = 2.0

_ENV_LOADED = False

logger = logging.getLogger(__name__)


class FMPHistoricalError(Exception):
    """Raised when FMP historical price fetch, response parsing, or export fails."""


def _ensure_dotenv() -> None:
    global _ENV_LOADED
    if _ENV_LOADED:
        return
    root = Path(__file__).resolve().parent
    load_dotenv(root / ".env")
    _ENV_LOADED = True


def load_api_key() -> str:
    """
    Read ``FMP_API_KEY`` from environment (after loading ``.env`` next to this package).

    Returns:
        API key string.

    Raises:
        FMPHistoricalError: if the key is missing or empty.
    """
    _ensure_dotenv()
    key = os.environ.get("FMP_API_KEY", "").strip()
    if not key:
        raise FMPHistoricalError(
            "FMP_API_KEY is not set. Add it to your .env file in the project root."
        )
    return key


def _subtract_months(d: date, months: int) -> date:
    """Subtract ``months`` calendar months from ``d`` (e.g. Jan 31 − 1 month → Dec 31)."""
    return d - relativedelta(months=months)


def _resolve_date_range(
    from_date: date | None,
    to_date: date | None,
) -> tuple[date, date]:
    """
    Resolve (from, to) for the API. Default: five calendar months ending today (local date).
    Partial overrides: only ``from_date`` -> through today; only ``to_date`` -> five months before ``to_date`` through ``to_date``.
    """
    today = date.today()
    if from_date is None and to_date is None:
        return _subtract_months(today, DEFAULT_MONTHS), today
    if from_date is not None and to_date is not None:
        if from_date > to_date:
            raise FMPHistoricalError(
                f"from_date ({from_date}) must be on or before to_date ({to_date})."
            )
        return from_date, to_date
    if from_date is not None:
        if from_date > today:
            raise FMPHistoricalError(
                f"from_date ({from_date}) cannot be after today ({today}) when to_date is omitted."
            )
        return from_date, today
    assert to_date is not None
    return _subtract_months(to_date, DEFAULT_MONTHS), to_date


def _parse_fmp_date(s: str) -> pd.Timestamp:
    ts = pd.to_datetime(s, format="%Y-%m-%d", errors="coerce", utc=False)
    if pd.isna(ts):
        raise FMPHistoricalError(
            f"Invalid date string (expected YYYY-MM-DD): {s!r}"
        )
    return ts


def _historical_eod_url() -> str:
    base = FMP_STABLE_BASE_URL.rstrip("/")
    return f"{base}/{HISTORICAL_EOD_FULL}"


def _extract_historical_rows(payload: Any, sym: str) -> list[Any]:
    """Normalize stable or legacy-shaped JSON into a list of daily rows."""
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        return []
    err = payload.get("Error Message") or payload.get("error")
    if err:
        raise FMPHistoricalError(f"FMP error for {sym}: {err}")
    hist = payload.get("historical")
    if isinstance(hist, list):
        return hist
    for key in ("data", "historicalStockList"):
        block = payload.get(key)
        if isinstance(block, list) and block:
            return block
    return []


def _request_historical_json(
    ticker: str,
    api_key: str,
    from_s: str,
    to_s: str,
) -> Any:
    url = _historical_eod_url()
    params = {
        "symbol": ticker.strip().upper(),
        "from": from_s,
        "to": to_s,
        "apikey": api_key,
    }
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            resp = requests.get(url, params=params, timeout=REQUEST_TIMEOUT)
            if resp.status_code in (429, 500, 502, 503, 504):
                if attempt < MAX_RETRIES:
                    wait = RETRY_BACKOFF_BASE ** (attempt - 1)
                    logger.warning(
                        "FMP HTTP %s for %s, retry %s/%s in %.1fs",
                        resp.status_code,
                        ticker,
                        attempt,
                        MAX_RETRIES,
                        wait,
                    )
                    time.sleep(wait)
                    continue
            if not resp.ok:
                body = (resp.text or "")[:500]
                raise FMPHistoricalError(
                    f"FMP request failed: HTTP {resp.status_code} for {ticker}. "
                    f"Response snippet: {body!r}"
                )
            try:
                data = resp.json()
            except ValueError as e:
                raise FMPHistoricalError(
                    f"Invalid JSON from FMP for {ticker}: {e}"
                ) from e
            return data
        except FMPHistoricalError:
            raise
        except requests.RequestException as e:
            if attempt < MAX_RETRIES:
                wait = RETRY_BACKOFF_BASE ** (attempt - 1)
                logger.warning(
                    "FMP request error for %s (%s), retry %s/%s in %.1fs",
                    ticker,
                    e,
                    attempt,
                    MAX_RETRIES,
                    wait,
                )
                time.sleep(wait)
            else:
                raise FMPHistoricalError(
                    f"Network error calling FMP for {ticker}: {e}"
                ) from e
    raise FMPHistoricalError(f"FMP request exhausted retries for {ticker}.")


def fetch_historical_prices(
    ticker: str,
    api_key: str | None = None,
    from_date: date | str | None = None,
    to_date: date | str | None = None,
) -> pd.DataFrame:
    """
    Fetch daily historical prices for ``ticker`` from FMP.

    If ``from_date`` and ``to_date`` are both omitted, uses the last five calendar months
    ending on today's local date.

    Args:
        ticker: Symbol, e.g. ``AAPL``.
        api_key: FMP API key; if ``None``, loaded via ``load_api_key()``.
        from_date: Start (inclusive), ``date`` or ``YYYY-MM-DD`` string.
        to_date: End (inclusive), ``date`` or ``YYYY-MM-DD`` string.

    Returns:
        DataFrame sorted ascending by date. Columns include at least date, open, high,
        low, close, and volume when present in the API response.

    Raises:
        FMPHistoricalError: on missing key, HTTP errors, empty history, or parse errors.
    """
    if not ticker or not str(ticker).strip():
        raise FMPHistoricalError("ticker must be a non-empty string.")

    fd = (
        _parse_fmp_date(from_date).date()
        if isinstance(from_date, str)
        else from_date
    )
    td = (
        _parse_fmp_date(to_date).date() if isinstance(to_date, str) else to_date
    )
    start_d, end_d = _resolve_date_range(fd, td)
    from_s = start_d.isoformat()
    to_s = end_d.isoformat()

    key = api_key if api_key is not None else load_api_key()
    sym = ticker.strip().upper()
    logger.info(
        "Fetching FMP historical prices for %s from %s to %s",
        sym,
        from_s,
        to_s,
    )

    raw = _request_historical_json(sym, key, from_s, to_s)
    try:
        historical = _extract_historical_rows(raw, sym)
    except FMPHistoricalError:
        raise
    if len(historical) == 0:
        raise FMPHistoricalError(
            f"No historical rows returned for {sym} (invalid ticker or no data in range)."
        )

    df = pd.DataFrame(historical)
    if "date" not in df.columns:
        raise FMPHistoricalError(
            f"FMP data for {sym} has no 'date' column. Columns: {list(df.columns)}"
        )

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    if df["date"].isna().all():
        raise FMPHistoricalError(f"Could not parse dates in FMP response for {sym}.")
    df = df.dropna(subset=["date"])
    df = df.sort_values("date", ascending=True).reset_index(drop=True)

    preferred = [
        "date",
        "open",
        "high",
        "low",
        "close",
        "adjClose",
        "volume",
    ]
    rest = sorted(c for c in df.columns if c not in preferred)
    ordered = [c for c in preferred if c in df.columns] + rest
    df = df[ordered]

    earliest = df["date"].iloc[0].date()
    if earliest > start_d:
        logger.warning(
            "Earliest returned date %s is after requested from %s for %s (plan limit or data gap).",
            earliest,
            start_d,
            sym,
        )

    logger.info(
        "Fetched %s rows for %s (%s .. %s)",
        len(df),
        sym,
        df["date"].iloc[0].date(),
        df["date"].iloc[-1].date(),
    )
    return df


def _safe_ticker_filename(ticker: str) -> str:
    t = ticker.strip().upper()
    return "".join(c if c.isalnum() or c in "-." else "_" for c in t)


def default_historical_csv_path(
    ticker: str, output_dir: str | Path = "data"
) -> Path:
    """
    Resolved path to ``{ticker}_historical_prices.csv`` under the project root
    (same naming as :func:`save_historical_csv` with default ``output_dir``).
    """
    root = Path(__file__).resolve().parent
    return (root / Path(output_dir) / f"{_safe_ticker_filename(ticker)}_historical_prices.csv").resolve()


def save_historical_csv(
    df: pd.DataFrame,
    ticker: str,
    output_dir: str | Path = "data",
) -> Path:
    """
    Write ``df`` to ``{ticker}_historical_prices.csv`` under ``output_dir``.

    Creates ``output_dir`` if it does not exist.

    Returns:
        Path to the written file.
    """
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    name = f"{_safe_ticker_filename(ticker)}_historical_prices.csv"
    path = out / name
    export = df.copy()
    if "date" in export.columns and pd.api.types.is_datetime64_any_dtype(
        export["date"]
    ):
        export["date"] = export["date"].dt.strftime("%Y-%m-%d")
    export.to_csv(path, index=False)
    logger.info("Wrote %s", path)
    return path.resolve()


def fetch_and_save_many(
    tickers: list[str],
    api_key: str | None = None,
    from_date: date | str | None = None,
    to_date: date | str | None = None,
    output_dir: str | Path = "data",
) -> dict[str, Path | str]:
    """
    Fetch and save each ticker; failures are isolated (one bad symbol does not abort).

    Returns:
        Mapping ticker -> Path on success, or error message string on failure.
    """
    results: dict[str, Path | str] = {}
    if not any((raw or "").strip() for raw in tickers):
        return results
    resolved_key = api_key if api_key is not None else load_api_key()
    for raw in tickers:
        t = (raw or "").strip()
        if not t:
            continue
        try:
            df = fetch_historical_prices(
                t,
                api_key=resolved_key,
                from_date=from_date,
                to_date=to_date,
            )
            path = save_historical_csv(df, t, output_dir=output_dir)
            results[t.upper()] = path
        except FMPHistoricalError as e:
            logger.error("Failed for %s: %s", t, e)
            results[t.upper()] = str(e)
        except Exception as e:
            logger.exception("Unexpected error for %s", t)
            results[t.upper()] = str(e)
    return results


def _parse_cli_date(s: str | None) -> date | None:
    if s is None or not str(s).strip():
        return None
    return _parse_fmp_date(s).date()


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s %(message)s",
    )
    parser = argparse.ArgumentParser(
        description="Fetch FMP historical prices and save CSV (default: last 5 months)."
    )
    parser.add_argument("--ticker", required=True, help="Symbol, e.g. AAPL")
    parser.add_argument("--from", dest="from_date", default=None, help="YYYY-MM-DD")
    parser.add_argument("--to", dest="to_date", default=None, help="YYYY-MM-DD")
    parser.add_argument(
        "--out-dir",
        default="data",
        help="Output directory (default: data)",
    )
    args = parser.parse_args()
    f = _parse_cli_date(args.from_date)
    t = _parse_cli_date(args.to_date)
    df = fetch_historical_prices(
        args.ticker, from_date=f, to_date=t
    )
    path = save_historical_csv(df, args.ticker, output_dir=args.out_dir)
    print(f"Saved {len(df)} rows to {path}")
