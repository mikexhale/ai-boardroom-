#!/usr/bin/env python3
"""One-shot GBM simulation for a ticker."""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps" / "worker"))

from src.analytics.monte_carlo import simulate_gbm  # noqa: E402
from src.data.market_data import YFinanceData  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("ticker")
    p.add_argument("--horizon", type=int, default=21)
    p.add_argument("--paths", type=int, default=10_000)
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()

    md = YFinanceData()
    bars = md.history(args.ticker.upper(), lookback_days=120)
    stats = simulate_gbm(bars["close"], horizon_days=args.horizon, paths=args.paths, seed=args.seed)
    print(json.dumps(asdict(stats), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
