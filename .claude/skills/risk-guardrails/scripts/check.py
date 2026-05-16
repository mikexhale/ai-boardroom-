#!/usr/bin/env python3
"""Pre-trade guardrail check."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps" / "worker"))

from src.config import settings  # noqa: E402
from src.trading.guardrails import PortfolioSnapshot, check  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--ticker", required=True)
    p.add_argument("--side", choices=["BUY", "SELL"], required=True)
    p.add_argument("--qty", type=int, required=True)
    p.add_argument("--price", type=float, required=True)
    p.add_argument("--sector", default="UNKNOWN")
    args = p.parse_args()

    snap = PortfolioSnapshot(
        nav=settings.portfolio_nav, cash=settings.portfolio_nav,
        positions={}, sector_exposure={}, realized_pnl_today=0.0,
    )
    r = check(ticker=args.ticker.upper(), side=args.side, qty=args.qty,
              price=args.price, sector=args.sector, snap=snap)
    print(json.dumps({"allowed": r.allowed, "reasons": r.reasons}, indent=2))
    return 0 if r.allowed else 2


if __name__ == "__main__":
    raise SystemExit(main())
