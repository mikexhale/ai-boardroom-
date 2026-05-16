---
name: alpaca-trade
description: Submit, list, or cancel Alpaca orders (paper or live). Use ONLY when the user explicitly asks to place a trade, check positions, or manage orders. Never auto-trigger.
---

# Alpaca Trade

Thin wrapper around `apps/worker/src/trading/broker.py`. Honors
`TRADING_MODE` from `.env`:

- `DRY_RUN` → no orders submitted, prints what would happen
- `PAPER`   → Alpaca paper account
- `LIVE_*`  → real money. **Confirm with the user before submitting.**

## Safety rules (must follow)

1. Always show the planned order (ticker, side, qty, limit) and ask the user
   to confirm BEFORE calling `--submit`.
2. Never bypass guardrails — the wrapper calls
   `apps.worker.src.trading.guardrails.check` first and refuses denied orders.
3. If `KILL_SWITCH=true`, refuse and tell the user.

## Tools

```bash
# Inspect account
python .claude/skills/alpaca-trade/scripts/account.py

# Plan an order (no submission)
python .claude/skills/alpaca-trade/scripts/order.py --ticker AAPL --side BUY --qty 10 --limit 200

# Submit (after explicit confirmation)
python .claude/skills/alpaca-trade/scripts/order.py --ticker AAPL --side BUY --qty 10 --limit 200 --submit
```
