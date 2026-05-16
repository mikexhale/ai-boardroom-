"""Top-level daily orchestrator.

Pipeline: universe → screener → Monte Carlo → council → guardrails → broker.
Runs end-to-end with the stub council; safe to invoke in DRY_RUN with no
network credentials — it only needs yfinance.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from dataclasses import asdict
from datetime import datetime

from src.agents.council import run_council
from src.agents.schemas import Recommendation
from src.analytics.monte_carlo import simulate_gbm
from src.analytics.screener import ScreenResult, screen
from src.config import TradingMode, settings
from src.data.market_data import MarketData, YFinanceData
from src.data.universe import default_universe
from src.trading.broker import make_broker
from src.trading.guardrails import PortfolioSnapshot, check
from src.trading.sizing import fixed_fractional_size


def _empty_snapshot() -> PortfolioSnapshot:
    return PortfolioSnapshot(
        nav=settings.portfolio_nav,
        cash=settings.portfolio_nav,
        positions={},
        sector_exposure={},
        realized_pnl_today=0.0,
    )


def _candidates(tickers: Iterable[str], md: MarketData, top_n: int) -> list[ScreenResult]:
    return screen(list(tickers), md, top_n=top_n)


def run(tickers: list[str] | None = None, top_n: int = 10, dry_run: bool = False) -> dict:
    started = datetime.utcnow().isoformat()
    if dry_run:
        # Force DRY_RUN regardless of env so an accidental --dry-run can never
        # leak into a paper/live order.
        settings.trading_mode = TradingMode.DRY_RUN

    md = YFinanceData()
    universe = tickers or default_universe()
    snap = _empty_snapshot()
    broker = make_broker()

    candidates = _candidates(universe, md, top_n=top_n)
    recommendations: list[Recommendation] = []
    submitted: list[dict] = []
    rejected: list[dict] = []

    for c in candidates:
        bars = md.history(c.ticker, lookback_days=120)
        mc = simulate_gbm(bars["close"], horizon_days=21, paths=10_000, seed=42)
        rec = run_council(c, mc)
        recommendations.append(rec)
        if rec.action != "BUY":
            continue

        qty = fixed_fractional_size(snap.nav, rec.entry, risk_pct=rec.size_pct_nav)
        if qty <= 0:
            rejected.append({"ticker": rec.ticker, "reason": "zero_qty"})
            continue

        gr = check(
            ticker=rec.ticker, side="BUY", qty=qty, price=rec.entry,
            sector="UNKNOWN", snap=snap,
        )
        if not gr.allowed:
            rejected.append({"ticker": rec.ticker, "reason": "; ".join(gr.reasons)})
            continue

        order = broker.submit(rec.ticker, "BUY", qty, limit_price=rec.entry)
        submitted.append({
            "ticker": rec.ticker, "qty": qty, "price": rec.entry,
            "broker_status": order.status, "broker_id": order.broker_order_id,
        })

    return {
        "started": started,
        "finished": datetime.utcnow().isoformat(),
        "mode": settings.trading_mode.value,
        "universe_size": len(universe),
        "candidates": [c.ticker for c in candidates],
        "recommendations": [r.model_dump() for r in recommendations],
        "submitted": submitted,
        "rejected": rejected,
    }


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--tickers", help="comma-separated override list")
    p.add_argument("--top", type=int, default=10)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args(argv)

    tickers = [t.strip().upper() for t in args.tickers.split(",")] if args.tickers else None
    out = run(tickers=tickers, top_n=args.top, dry_run=args.dry_run)
    json.dump(out, sys.stdout, indent=2, default=lambda o: asdict(o) if hasattr(o, "__dataclass_fields__") else str(o))
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
