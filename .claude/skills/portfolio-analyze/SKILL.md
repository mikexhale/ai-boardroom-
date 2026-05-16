---
name: portfolio-analyze
description: Compute portfolio NAV, exposure by sector, P&L, and concentration metrics from current Alpaca positions. Use when the user asks "how am I doing?", "show my portfolio", or wants pre-trade exposure context.
---

# Portfolio Analyze

Read-only. Pulls live positions from Alpaca (paper or live), computes
exposure breakdowns, and returns a structured snapshot the council uses for
the daily run.

## Tool

```bash
python .claude/skills/portfolio-analyze/scripts/snapshot.py
```

Outputs JSON:
- `nav`, `cash`, `equity`
- `positions[]` — ticker, qty, market_value, unrealized_pnl, weight_pct_nav
- `concentration` — top-3 names as % of NAV
- `gross_exposure_pct`, `net_exposure_pct`

## Notes
- In `DRY_RUN`, returns a synthetic snapshot from `PORTFOLIO_NAV` env var.
- Sector data isn't pulled live — uses a static map; expand as needed.
