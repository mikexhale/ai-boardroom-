"""Cacheable prompt blocks for the Anthropic council.

Keep these stable. Every change invalidates the prompt cache and increases
per-run cost. The system prompts live in `personas.py`; this module holds the
shared output contract and context formatter.
"""
from __future__ import annotations

from src.agents.schemas import CouncilVote
from src.analytics.monte_carlo import MCStats
from src.analytics.screener import ScreenResult

COUNCIL_OUTPUT_CONTRACT = """\
You are participating in a daily investment council. Reply in EXACTLY this format,
no preamble, no markdown, no extra lines:

DECISION: <one of: BUY | HOLD | SELL | VETO | APPROVE>
RATIONALE: <one sentence, cite a specific number from the context>

VETO and APPROVE are reserved for the Risk Officer role. Other roles must use
BUY, HOLD, or SELL.
"""


def format_candidate_context(scr: ScreenResult, mc: MCStats) -> str:
    """Pre-computed market context — no tools needed for v1."""
    return (
        f"Ticker: {scr.ticker}\n"
        f"Last price: ${scr.last_price:.2f}\n"
        f"50-day SMA: ${scr.sma_50:.2f}  |  200-day SMA: ${scr.sma_200:.2f}\n"
        f"RSI(14): {scr.rsi_14:.1f}\n"
        f"20-day return: {scr.ret_20d:+.2%}\n"
        f"Avg daily $ volume: ${scr.adv_usd:,.0f}\n"
        f"Composite trend/momentum score: {scr.score:+.3f}\n"
        f"Screener flags: {', '.join(scr.flags) or 'none'}\n"
        f"\n"
        f"Monte Carlo ({mc.paths:,} paths, {mc.horizon_days}-day horizon):\n"
        f"  Spot: ${mc.spot:.2f}\n"
        f"  P5/P25/P50/P75/P95: ${mc.p5:.2f} / ${mc.p25:.2f} / ${mc.p50:.2f} / ${mc.p75:.2f} / ${mc.p95:.2f}\n"
        f"  Expected return: {mc.expected_return:+.2%}\n"
        f"  Probability of positive return: {mc.prob_positive:.0%}\n"
        f"  Annualized drift: {mc.annualized_drift:+.2%}  |  Annualized vol: {mc.annualized_vol:.2%}\n"
    )


def format_votes_for_risk(votes: list[CouncilVote]) -> str:
    rows = [f"- {v.role}: {v.decision} — {v.rationale}" for v in votes]
    return "Prior council votes:\n" + "\n".join(rows)
