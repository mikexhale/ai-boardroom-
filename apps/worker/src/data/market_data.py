"""Market data interface + yfinance implementation.

Swap the implementation (Polygon, Alpaca Market Data) before going LIVE — the
rest of the pipeline depends only on the `MarketData` Protocol below.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Protocol

import pandas as pd
import yfinance as yf
from tenacity import retry, stop_after_attempt, wait_exponential


@dataclass(frozen=True)
class Bar:
    date: date
    open: float
    high: float
    low: float
    close: float
    volume: int


class MarketData(Protocol):
    def history(self, ticker: str, lookback_days: int) -> pd.DataFrame: ...
    def last_price(self, ticker: str) -> float: ...
    def avg_daily_volume_usd(self, ticker: str, lookback_days: int = 20) -> float: ...


class YFinanceData:
    """Free, unofficial. Acceptable for dev/paper. Replace before LIVE."""

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=8))
    def history(self, ticker: str, lookback_days: int) -> pd.DataFrame:
        end = date.today()
        start = end - timedelta(days=int(lookback_days * 1.6) + 5)
        df = yf.download(
            ticker,
            start=start.isoformat(),
            end=(end + timedelta(days=1)).isoformat(),
            progress=False,
            auto_adjust=True,
        )
        if df.empty:
            raise ValueError(f"no data for {ticker}")
        df.columns = [c.lower() if isinstance(c, str) else c[0].lower() for c in df.columns]
        return df.tail(lookback_days)

    def last_price(self, ticker: str) -> float:
        df = self.history(ticker, 2)
        return float(df["close"].iloc[-1])

    def avg_daily_volume_usd(self, ticker: str, lookback_days: int = 20) -> float:
        df = self.history(ticker, lookback_days)
        return float((df["close"] * df["volume"]).mean())
