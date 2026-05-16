---
name: investment-research
description: Pull price history, fundamentals, news, and screener metrics for one or more tickers. Use when the user asks to research a stock or build a watchlist.
---

# Investment Research

Wraps the project's `apps/worker/src/data` and `apps/worker/src/analytics`
modules so you can quickly inspect any ticker without spinning up the full
worker.

## When to use
- "Research NVDA" / "what does the screener say about TSLA?"
- Building or reviewing a watchlist
- Checking liquidity / trend / momentum before recommending a trade

## Tools

```bash
python .claude/skills/investment-research/scripts/research.py <TICKER> [--lookback 220]
```

Prints: last price, 50/200 SMA, RSI(14), 20-day return, average dollar volume,
composite screener score, and any flags (`below_min_price`, `below_sma200`...).

## Notes
- Uses **yfinance** (free, rate-limited). Don't loop over hundreds of tickers
  here — use the worker's screener job for that.
- For a full multi-ticker scan, invoke the worker:
  `cd apps/worker && python -m src.jobs.daily_run --dry-run`
