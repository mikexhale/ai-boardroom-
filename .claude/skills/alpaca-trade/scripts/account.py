#!/usr/bin/env python3
"""Show Alpaca account state. Read-only."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps" / "worker"))

from src.config import TradingMode, settings  # noqa: E402


def main() -> int:
    if settings.trading_mode == TradingMode.DRY_RUN:
        print(json.dumps({
            "mode": "DRY_RUN",
            "note": "no Alpaca call made — set TRADING_MODE=PAPER or LIVE_* to query",
        }, indent=2))
        return 0

    from alpaca.trading.client import TradingClient  # noqa: E402

    if settings.trading_mode == TradingMode.PAPER:
        key, sec, paper = settings.alpaca_api_key_paper, settings.alpaca_secret_paper, True
    else:
        key, sec, paper = settings.alpaca_api_key_live, settings.alpaca_secret_live, False

    client = TradingClient(key, sec, paper=paper)
    acct = client.get_account()
    positions = client.get_all_positions()
    print(json.dumps({
        "mode": settings.trading_mode.value,
        "equity": float(acct.equity),
        "cash": float(acct.cash),
        "buying_power": float(acct.buying_power),
        "positions": [
            {"symbol": p.symbol, "qty": int(p.qty), "market_value": float(p.market_value)}
            for p in positions
        ],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
