---
name: daily-brief
description: Generate the daily investment-council brief (markdown summary of recommendations, P&L, and rejections) from the latest worker run. Use for the morning recap or to prep a Slack post.
---

# Daily Brief

Reads the latest worker run output (JSON from `daily_run`) and produces a
human-readable markdown brief suitable for Slack/email.

## Tool

```bash
# Run it now and brief in one shot:
python .claude/skills/daily-brief/scripts/brief.py --tickers AAPL,MSFT,NVDA

# Or brief from a previously captured JSON:
python .claude/skills/daily-brief/scripts/brief.py --from-file run.json
```

Output: markdown with sections — Mode, Top Recommendations, Rejected (and why),
Submitted Orders.
