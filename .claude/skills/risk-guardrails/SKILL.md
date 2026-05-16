---
name: risk-guardrails
description: Run a proposed trade through the project's pre-trade rule engine and explain why it's allowed or rejected. Use before any order is submitted manually.
---

# Risk Guardrails

Calls `apps/worker/src/trading/guardrails.py:check`. Same function the daily
council uses — single source of truth for trade safety.

Rules enforced (defaults from `.env`):
- Kill switch
- Restricted-list ticker
- Earnings blackout (T-1 to T+1)
- Min price ($5)
- Position-size cap (5% NAV per name, post-trade)
- Sector cap (25% NAV, post-trade)
- Daily-loss circuit breaker (-2% NAV halts new BUYs; SELL/TRIM allowed)
- Insufficient cash

## Tool

```bash
python .claude/skills/risk-guardrails/scripts/check.py \
  --ticker AAPL --side BUY --qty 50 --price 200 --sector TECH
```

Returns `{"allowed": bool, "reasons": [...]}`.
