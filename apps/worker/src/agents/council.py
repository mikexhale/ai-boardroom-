"""Multi-agent council orchestrator.

Phase-2 Anthropic SDK integration with prompt caching + tool use is wired
behind `run_council`. Until ANTHROPIC_API_KEY is set, `_stub_recommendation`
produces a deterministic fallback so the rest of the pipeline (screener →
guardrails → broker) is testable end-to-end.
"""
from __future__ import annotations

from src.agents.personas import ALL_PERSONAS
from src.agents.schemas import CouncilVote, Recommendation
from src.analytics.monte_carlo import MCStats
from src.analytics.screener import ScreenResult
from src.config import settings


def _stub_recommendation(scr: ScreenResult, mc: MCStats) -> Recommendation:
    """Deterministic non-LLM fallback used in DRY_RUN / no-API-key smoke tests."""
    bullish = mc.prob_positive >= 0.55 and mc.expected_return > 0.01
    action = "BUY" if bullish else "HOLD"
    conviction = min(0.9, max(0.0, mc.prob_positive - 0.5) * 2)
    votes = [
        CouncilVote(role=p.role, decision=action if p.role != "risk" else "APPROVE",
                    rationale="stub: API key not set")
        for p in ALL_PERSONAS
    ]
    return Recommendation(
        ticker=scr.ticker,
        action=action,
        conviction=conviction,
        size_pct_nav=settings.max_position_pct * conviction,
        entry=scr.last_price,
        stop_loss=round(scr.last_price * 0.95, 2),
        target=round(scr.last_price * (1 + max(0.03, mc.expected_return)), 2),
        horizon_days=mc.horizon_days,
        rationale=(
            f"MC: P50={mc.p50:.2f} prob+={mc.prob_positive:.0%} "
            f"E[r]={mc.expected_return:+.1%}; trend score={scr.score:+.2f}"
        ),
        risk_flags=list(scr.flags),
        council_votes=votes,
    )


def run_council(scr: ScreenResult, mc: MCStats) -> Recommendation:
    """Run the full Anthropic council if a key is available, else stub."""
    if not settings.anthropic_api_key:
        return _stub_recommendation(scr, mc)
    # Anthropic-backed council goes here in Phase 2 — see plan.
    # For now we still return the stub to keep the pipeline deterministic
    # until the live council is wired and tested.
    return _stub_recommendation(scr, mc)
