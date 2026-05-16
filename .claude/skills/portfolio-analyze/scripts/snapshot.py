#!/usr/bin/env python3
"""Portfolio snapshot — sources from Alpaca in non-DRY_RUN modes."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps" / "worker"))

from src.config import TradingMode, settings  # noqa: E402


def _dry() -> dict:
    return {
        "mode": "DRY_RUN",
        "nav": settings.portfolio_nav,
        "cash": settings.portfolio_nav,
        "equity": settings.portfolio_nav,
        "positions": [],
        "concentration_top3_pct": 0.0,
        "gross_exposure_pct": 0.0,
        "net_exposure_pct": 0.0,
    }


def main() -> int:
    if settings.trading_mode == TradingMode.DRY_RUN:
        print(json.dumps(_dry(), indent=2))
        return 0

    from alpaca.trading.client import TradingClient  # noqa: E402

    if settings.trading_mode == TradingMode.PAPER:
        key, sec, paper = settings.alpaca_api_key_paper, settings.alpaca_secret_paper, True
    else:
        key, sec, paper = settings.alpaca_api_key_live, settings.alpaca_secret_live, False

    client = TradingClient(key, sec, paper=paper)
    acct = client.get_account()
    positions = client.get_all_positions()
    nav = float(acct.equity)
    rows = []
    for p in positions:
        mv = float(p.market_value)
        rows.append({
            "ticker": p.symbol,
            "qty": int(p.qty),
            "market_value": mv,
            "unrealized_pnl": float(p.unrealized_pl),
            "weight_pct_nav": (mv / nav) if nav else 0.0,
        })
    rows.sort(key=lambda r: r["market_value"], reverse=True)
    top3 = sum(r["weight_pct_nav"] for r in rows[:3])
    gross = sum(abs(r["market_value"]) for r in rows) / nav if nav else 0.0
    net = sum(r["market_value"] for r in rows) / nav if nav else 0.0

    print(json.dumps({
        "mode": settings.trading_mode.value,
        "nav": nav,
        "cash": float(acct.cash),
        "equity": nav,
        "positions": rows,
        "concentration_top3_pct": top3,
        "gross_exposure_pct": gross,
        "net_exposure_pct": net,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
