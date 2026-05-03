"""Load and validate historical price CSVs for charting."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from fmp_historical import default_historical_csv_path


class ChartDataError(Exception):
    """Raised when a historical CSV cannot be loaded or is invalid for charting."""


def csv_path_for_ticker(ticker: str) -> Path:
    return default_historical_csv_path(ticker)


def _prepare_frame(df: pd.DataFrame) -> pd.DataFrame:
    if df.empty:
        raise ChartDataError("CSV is empty.")
    if "date" not in df.columns:
        raise ChartDataError(
            f"Missing 'date' column. Found columns: {list(df.columns)}"
        )
    out = df.copy()
    out["date"] = pd.to_datetime(out["date"], errors="coerce")
    if out["date"].isna().all():
        raise ChartDataError("Could not parse any values in the 'date' column.")
    out = out.dropna(subset=["date"])
    out = out.sort_values("date", ascending=True).reset_index(drop=True)
    if out.empty:
        raise ChartDataError("No rows left after parsing dates.")
    return out


def load_historical_csv(path: Path) -> pd.DataFrame:
    if not path.is_file():
        raise ChartDataError(
            f"No file at `{path}`. Use **Import historical data** first, or upload a CSV."
        )
    df = pd.read_csv(path)
    return _prepare_frame(df)


def load_historical_upload(file: Any) -> pd.DataFrame:
    if file is None:
        raise ChartDataError("Choose a CSV file to upload.")
    df = pd.read_csv(file)
    return _prepare_frame(df)
