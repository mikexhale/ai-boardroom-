"""End-to-end pipeline test using synthetic market data — no network."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.analytics.monte_carlo import simulate_gbm
from src.analytics.screener import screen
from src.config import TradingMode, settings


class _FakeMarketData:
    """Generates a deterministic upward-trending series per ticker."""

    def __init__(self, n: int = 250, mu: float = 0.0008, sigma: float = 0.015):
        self.n = n
        self.mu = mu
        self.sigma = sigma

    def _series(self, ticker: str) -> pd.DataFrame:
        seed = abs(hash(ticker)) % (2**32)
        rng = np.random.default_rng(seed)
        rets = rng.normal(self.mu, self.sigma, self.n)
        prices = 100 * np.exp(np.cumsum(rets))
        return pd.DataFrame({
            "open": prices, "high": prices * 1.005, "low": prices * 0.995,
            "close": prices, "volume": rng.integers(5_000_000, 20_000_000, self.n),
        })

    def history(self, ticker: str, lookback_days: int) -> pd.DataFrame:
        df = self._series(ticker)
        return df.tail(lookback_days)

    def last_price(self, ticker: str) -> float:
        return float(self._series(ticker)["close"].iloc[-1])

    def avg_daily_volume_usd(self, ticker: str, lookback_days: int = 20) -> float:
        df = self._series(ticker).tail(lookback_days)
        return float((df["close"] * df["volume"]).mean())


def test_screener_returns_results_on_synthetic_data():
    md = _FakeMarketData()
    results = screen(["AAA", "BBB", "CCC", "DDD", "EEE"], md, top_n=3)
    assert 1 <= len(results) <= 3
    for r in results:
        assert r.last_price > 0
        assert r.adv_usd > 0


def test_full_pipeline_dry_run(monkeypatch):
    """Run the screener → MC → council stub on synthetic data."""
    from src.agents.council import _stub_recommendation

    monkeypatch.setattr(settings, "trading_mode", TradingMode.DRY_RUN)
    md = _FakeMarketData()
    candidates = screen(["AAA", "BBB", "CCC"], md, top_n=2)
    assert candidates, "screener should produce at least one candidate"

    for c in candidates:
        bars = md.history(c.ticker, lookback_days=120)
        mc = simulate_gbm(bars["close"], horizon_days=21, paths=2_000, seed=1)
        rec = _stub_recommendation(c, mc)
        assert rec.ticker == c.ticker
        assert rec.action in {"BUY", "HOLD", "SELL", "TRIM"}
        assert 0.0 <= rec.conviction <= 1.0
        assert rec.stop_loss < rec.entry < rec.target if rec.action == "BUY" else True
