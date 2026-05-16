import numpy as np
import pandas as pd
import pytest

from src.analytics.monte_carlo import simulate_gbm


def _series(n: int = 120, mu: float = 0.0005, sigma: float = 0.02, seed: int = 1) -> pd.Series:
    rng = np.random.default_rng(seed)
    rets = rng.normal(mu, sigma, n)
    return pd.Series(100 * np.exp(np.cumsum(rets)))


def test_deterministic_with_seed():
    s = _series()
    a = simulate_gbm(s, horizon_days=21, paths=2_000, seed=7)
    b = simulate_gbm(s, horizon_days=21, paths=2_000, seed=7)
    assert a == b


def test_percentiles_ordered():
    s = _series()
    r = simulate_gbm(s, horizon_days=21, paths=5_000, seed=1)
    assert r.p5 <= r.p25 <= r.p50 <= r.p75 <= r.p95


def test_prob_positive_in_unit_interval():
    s = _series()
    r = simulate_gbm(s, horizon_days=21, paths=5_000, seed=1)
    assert 0.0 <= r.prob_positive <= 1.0


def test_short_series_raises():
    s = _series(n=10)
    with pytest.raises(ValueError):
        simulate_gbm(s)
