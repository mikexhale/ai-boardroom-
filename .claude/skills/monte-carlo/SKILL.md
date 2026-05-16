---
name: monte-carlo
description: Run a Geometric Brownian Motion price simulation for a ticker and return the P5/P50/P95 distribution + probability of positive return. Use when the user asks about expected price ranges, "what's the downside on X", or backstops a trade idea with a sim.
---

# Monte Carlo

Reuses `apps/worker/src/analytics/monte_carlo.py`. Same engine the council uses
during the daily run, just exposed as a one-shot CLI.

## Tool

```bash
python .claude/skills/monte-carlo/scripts/simulate.py <TICKER> [--horizon 21] [--paths 10000] [--seed 42]
```

Output: JSON with `spot, p5, p25, p50, p75, p95, expected_return, prob_positive,
annualized_drift, annualized_vol`.

## Limitations (state these in any user-facing summary)

- GBM assumes log-normal returns and **constant** drift/vol over the horizon
- Underestimates fat tails — earnings, macro shocks, regime breaks
- Ignores dividends, gaps, microstructure
- Use as one input, not the decision
