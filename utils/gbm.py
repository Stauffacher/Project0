"""
Geometric Brownian Motion (GBM) parameter estimation and Monte Carlo paths.

Uses annualized drift/volatility from daily log returns (252 trading days/year).
"""

from __future__ import annotations

from typing import Any

import numpy as np

TRADING_DAYS_PER_YEAR = 252


class GBMParams:
    """Estimated GBM inputs from a close-price series."""

    __slots__ = (
        "s0",
        "mu_daily",
        "sigma_daily",
        "mu_annual",
        "sigma_annual",
        "n_returns",
    )

    def __init__(
        self,
        s0: float,
        mu_daily: float,
        sigma_daily: float,
        mu_annual: float,
        sigma_annual: float,
        n_returns: int,
    ) -> None:
        self.s0 = s0
        self.mu_daily = mu_daily
        self.sigma_daily = sigma_daily
        self.mu_annual = mu_annual
        self.sigma_annual = sigma_annual
        self.n_returns = n_returns


def estimate_gbm_params(
    close_prices: np.ndarray | list[float],
    trading_days_per_year: int = TRADING_DAYS_PER_YEAR,
) -> GBMParams:
    """
    Estimate drift and volatility from log returns r_t = ln(S_t / S_{t-1}).

    μ_daily = mean(r_t), σ_daily = std(r_t) with ddof=1 (sample).
    Annualized: μ_annual = μ_daily * 252, σ_annual = σ_daily * sqrt(252).
    S₀ is the last observed price.
    """
    s = np.asarray(close_prices, dtype=float)
    s = s[np.isfinite(s)]
    if s.size < 2:
        raise ValueError("Need at least two valid close prices to estimate parameters.")
    log_r = np.diff(np.log(s))
    if log_r.size == 0:
        raise ValueError("No log returns computed.")
    mu_d = float(np.mean(log_r))
    sigma_d = float(np.std(log_r, ddof=1)) if log_r.size > 1 else 0.0
    mu_a = mu_d * trading_days_per_year
    sigma_a = sigma_d * np.sqrt(trading_days_per_year)
    s0 = float(s[-1])
    return GBMParams(
        s0=s0,
        mu_daily=mu_d,
        sigma_daily=sigma_d,
        mu_annual=mu_a,
        sigma_annual=sigma_a,
        n_returns=int(log_r.size),
    )


def simulate_gbm_paths(
    s0: float,
    mu_annual: float,
    sigma_annual: float,
    years: int,
    n_paths: int,
    *,
    trading_days_per_year: int = TRADING_DAYS_PER_YEAR,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """
    Vectorized GBM Monte Carlo: S_{t+1} = S_t * exp((μ - 0.5σ²)Δt + σ√(Δt) ε).

    Δt = 1/252. Steps = years * 252.

    Returns:
        Array shape ``(steps + 1, n_paths)`` with S₀ in row 0.
    """
    if s0 <= 0:
        raise ValueError("Initial price S0 must be positive.")
    if n_paths < 1:
        raise ValueError("n_paths must be at least 1.")
    if years < 1:
        raise ValueError("years must be at least 1.")
    dt = 1.0 / trading_days_per_year
    steps = int(years * trading_days_per_year)
    if rng is None:
        rng = np.random.default_rng()
    eps = rng.standard_normal(size=(steps, n_paths))
    drift = (mu_annual - 0.5 * sigma_annual**2) * dt
    diffusion = sigma_annual * np.sqrt(dt) * eps
    increments = drift + diffusion
    log_s = np.log(s0) + np.cumsum(increments, axis=0)
    paths = np.exp(log_s)
    out = np.vstack([np.full(n_paths, s0, dtype=float), paths])
    return out


def simulation_summary(paths: np.ndarray) -> dict[str, Any]:
    """Per-step mean and percentile bands across paths (axis 1)."""
    return {
        "mean": np.mean(paths, axis=1),
        "p05": np.percentile(paths, 5, axis=1),
        "p50": np.percentile(paths, 50, axis=1),
        "p95": np.percentile(paths, 95, axis=1),
        "final": paths[-1, :],
    }
