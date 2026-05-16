#!/usr/bin/env python3
"""Quick single-ticker research. Reuses the worker's screener."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# Add worker to path so we can reuse its modules.
ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps" / "worker"))

from src.analytics.screener import screen_one  # noqa: E402
from src.data.market_data import YFinanceData  # noqa: E402


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("ticker")
    p.add_argument("--lookback", type=int, default=220)
    args = p.parse_args()

    md = YFinanceData()
    r = screen_one(args.ticker.upper(), md)
    if r is None:
        print(f"no data for {args.ticker}", file=sys.stderr)
        return 1
    print(json.dumps(r.__dict__, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
