"""Geometric Brownian Motion price simulation.

Limitations (read before trusting outputs):
- Assumes log-normal returns; underestimates fat tails.
- Constant drift/vol over the horizon — fails through earnings & regime shifts.
- Ignores dividends, gaps, microstructure.
Use the percentiles as ONE input to the council, not the decision.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class MCStats:
    spot: float
    horizon_days: int
    paths: int
    p5: float
    p25: float
    p50: float
    p75: float
    p95: float
    expected_return: float
    prob_positive: float
    annualized_drift: float
    annualized_vol: float


def _log_returns(close: pd.Series) -> np.ndarray:
    arr = np.log(close.to_numpy(dtype=float))
    return np.diff(arr)


def simulate_gbm(
    close: pd.Series,
    horizon_days: int = 21,
    paths: int = 10_000,
    seed: int | None = None,
) -> MCStats:
    if len(close) < 30:
        raise ValueError("need at least 30 closes for stable drift/vol estimates")

    rets = _log_returns(close)
    mu_d = float(np.mean(rets))
    sigma_d = float(np.std(rets, ddof=1))

    rng = np.random.default_rng(seed)
    shocks = rng.standard_normal((paths, horizon_days))
    drift = mu_d - 0.5 * sigma_d**2
    log_paths = drift + sigma_d * shocks
    cum_log = np.cumsum(log_paths, axis=1)
    spot = float(close.iloc[-1])
    terminal = spot * np.exp(cum_log[:, -1])

    pcts = np.percentile(terminal, [5, 25, 50, 75, 95])
    expected_return = float(np.mean(terminal) / spot - 1.0)
    prob_positive = float(np.mean(terminal > spot))

    return MCStats(
        spot=spot,
        horizon_days=horizon_days,
        paths=paths,
        p5=float(pcts[0]),
        p25=float(pcts[1]),
        p50=float(pcts[2]),
        p75=float(pcts[3]),
        p95=float(pcts[4]),
        expected_return=expected_return,
        prob_positive=prob_positive,
        annualized_drift=mu_d * 252,
        annualized_vol=sigma_d * np.sqrt(252),
    )
