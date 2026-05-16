"""Funnel ~700 tickers down to a daily candidate list before any LLM call."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from src.config import settings
from src.data.market_data import MarketData


@dataclass(frozen=True)
class ScreenResult:
    ticker: str
    last_price: float
    sma_50: float
    sma_200: float
    rsi_14: float
    ret_20d: float
    adv_usd: float
    score: float
    flags: tuple[str, ...]


def _rsi(close: pd.Series, length: int = 14) -> float:
    delta = close.diff().dropna()
    up = delta.clip(lower=0).rolling(length).mean()
    dn = (-delta.clip(upper=0)).rolling(length).mean()
    rs = up / dn.replace(0, np.nan)
    return float(100 - 100 / (1 + rs.iloc[-1])) if not rs.empty else float("nan")


def _sma(close: pd.Series, length: int) -> float:
    return float(close.tail(length).mean()) if len(close) >= length else float("nan")


def screen_one(ticker: str, md: MarketData) -> ScreenResult | None:
    try:
        bars = md.history(ticker, lookback_days=220)
    except Exception:
        return None
    if len(bars) < 60:
        return None

    close = bars["close"]
    last = float(close.iloc[-1])
    sma50 = _sma(close, 50)
    sma200 = _sma(close, 200)
    rsi = _rsi(close)
    ret20 = float(close.iloc[-1] / close.iloc[-21] - 1.0) if len(close) >= 21 else 0.0
    adv = float((close * bars["volume"]).tail(20).mean())

    flags: list[str] = []
    if last < settings.min_price:
        flags.append("below_min_price")
    if adv < settings.min_adv_usd:
        flags.append("below_min_adv")
    if not np.isnan(sma50) and last < sma50:
        flags.append("below_sma50")
    if not np.isnan(sma200) and last < sma200:
        flags.append("below_sma200")

    # Composite score: trend + momentum, penalized by overbought RSI.
    trend = 0.0
    if not np.isnan(sma50) and not np.isnan(sma200):
        trend = (last / sma50 - 1) + (last / sma200 - 1)
    rsi_pen = 0.0 if np.isnan(rsi) else max(0.0, (rsi - 70) / 30) * -0.5
    score = ret20 + 0.5 * trend + rsi_pen

    return ScreenResult(
        ticker=ticker,
        last_price=last,
        sma_50=sma50,
        sma_200=sma200,
        rsi_14=rsi,
        ret_20d=ret20,
        adv_usd=adv,
        score=score,
        flags=tuple(flags),
    )


def screen(tickers: list[str], md: MarketData, top_n: int = 30) -> list[ScreenResult]:
    results: list[ScreenResult] = []
    for t in tickers:
        r = screen_one(t, md)
        if r is None:
            continue
        if "below_min_price" in r.flags or "below_min_adv" in r.flags:
            continue
        results.append(r)
    results.sort(key=lambda r: r.score, reverse=True)
    return results[:top_n]
