"""Universe of tradable tickers.

For Phase 0/1 we ship a small static seed list. Phase 2 will fetch the live
S&P 500 and NASDAQ 100 constituents on a weekly cron and persist to Supabase.
"""
from __future__ import annotations

# Seed list — covers the screener test path. Replace with full constituents in Phase 2.
SP500_SEED = [
    "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "BRK-B", "JPM", "V",
    "UNH", "XOM", "JNJ", "WMT", "PG", "MA", "HD", "CVX", "LLY", "AVGO",
    "ABBV", "PEP", "KO", "MRK", "BAC", "COST", "ADBE", "CRM", "MCD", "TMO",
]

NDX100_SEED = [
    "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "AVGO", "PEP", "COST",
    "CSCO", "ADBE", "NFLX", "AMD", "INTC", "QCOM", "TXN", "AMAT", "INTU", "BKNG",
]

POPULAR_SMALLCAPS_SEED = [
    "PLTR", "RIVN", "RBLX", "SOFI", "RKT", "AFRM", "U", "SNOW", "DDOG", "NET",
]

ETFS = ["SPY", "QQQ", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLI", "XLY"]


def default_universe() -> list[str]:
    return sorted(set(SP500_SEED + NDX100_SEED + POPULAR_SMALLCAPS_SEED + ETFS))
