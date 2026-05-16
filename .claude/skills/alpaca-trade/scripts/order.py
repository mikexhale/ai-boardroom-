#!/usr/bin/env python3
"""Plan or submit a single order through the project's broker wrapper."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps" / "worker"))

from src.config import settings  # noqa: E402
from src.trading.broker import make_broker  # noqa: E402
from src.trading.guardrails import PortfolioSnapshot, check  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--ticker", required=True)
    p.add_argument("--side", choices=["BUY", "SELL"], required=True)
    p.add_argument("--qty", type=int, required=True)
    p.add_argument("--limit", type=float, required=True)
    p.add_argument("--sector", default="UNKNOWN")
    p.add_argument("--submit", action="store_true",
                   help="actually submit (otherwise dry-plan only)")
    args = p.parse_args()

    snap = PortfolioSnapshot(
        nav=settings.portfolio_nav, cash=settings.portfolio_nav,
        positions={}, sector_exposure={}, realized_pnl_today=0.0,
    )
    gr = check(ticker=args.ticker.upper(), side=args.side, qty=args.qty,
               price=args.limit, sector=args.sector, snap=snap)
    if not gr.allowed:
        print(json.dumps({"allowed": False, "reasons": gr.reasons}, indent=2))
        return 2

    plan = {
        "mode": settings.trading_mode.value,
        "ticker": args.ticker.upper(), "side": args.side,
        "qty": args.qty, "limit": args.limit,
        "submitted": False,
    }
    if not args.submit:
        plan["note"] = "dry plan — pass --submit to actually place this order"
        print(json.dumps(plan, indent=2))
        return 0

    broker = make_broker()
    res = broker.submit(args.ticker.upper(), args.side, args.qty, limit_price=args.limit)
    plan["submitted"] = True
    plan["broker_status"] = res.status
    plan["broker_id"] = res.broker_order_id
    print(json.dumps(plan, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
