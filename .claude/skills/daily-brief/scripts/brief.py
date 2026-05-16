#!/usr/bin/env python3
"""Render a markdown brief from a daily-run JSON output."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "apps" / "worker"))


def render(run: dict) -> str:
    lines = [
        f"# Daily Investment Brief — {run.get('finished', '?')}",
        "",
        f"- **Mode:** `{run.get('mode')}`",
        f"- **Universe scanned:** {run.get('universe_size')}",
        f"- **Candidates:** {len(run.get('candidates', []))}",
        f"- **Submitted orders:** {len(run.get('submitted', []))}",
        f"- **Rejected:** {len(run.get('rejected', []))}",
        "",
        "## Top Recommendations",
    ]
    for r in run.get("recommendations", []):
        lines.append(
            f"- **{r['ticker']}** — {r['action']} (conv {r['conviction']:.2f}) "
            f"entry {r['entry']:.2f} stop {r['stop_loss']:.2f} target {r['target']:.2f}"
        )
        lines.append(f"  - {r['rationale']}")

    if run.get("submitted"):
        lines += ["", "## Submitted"]
        for s in run["submitted"]:
            lines.append(
                f"- {s['ticker']} {s.get('qty')} @ {s.get('price')} → {s.get('broker_status')}"
            )
    if run.get("rejected"):
        lines += ["", "## Rejected"]
        for r in run["rejected"]:
            lines.append(f"- {r['ticker']}: {r['reason']}")
    return "\n".join(lines) + "\n"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--from-file")
    p.add_argument("--tickers")
    args = p.parse_args()

    if args.from_file:
        run = json.loads(Path(args.from_file).read_text())
    else:
        from src.jobs.daily_run import run as run_daily

        tickers = [t.strip().upper() for t in args.tickers.split(",")] if args.tickers else None
        run = run_daily(tickers=tickers, dry_run=True)

    sys.stdout.write(render(run))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
