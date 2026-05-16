"""Real Anthropic-backed multi-agent council.

Uses prompt caching on the system block (persona system prompt + output
contract) so repeat calls in the same daily run get cache hits on the static
preamble. Only the candidate context varies per call.

Tool use is intentionally NOT wired in v1 — context is pre-computed. Tool use
will be added in Phase 3 once we want personas to fetch additional data
(news, fundamentals) selectively.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from src.agents.personas import ALL_PERSONAS, FUNDAMENTAL, MACRO, QUANT, RISK, TECHNICAL, Persona
from src.agents.prompts import (
    COUNCIL_OUTPUT_CONTRACT,
    format_candidate_context,
    format_votes_for_risk,
)
from src.agents.schemas import Action, CouncilVote, Recommendation
from src.analytics.monte_carlo import MCStats
from src.analytics.screener import ScreenResult
from src.config import Settings
from src.config import settings as default_settings


@dataclass(frozen=True)
class _ParsedVote:
    decision: str
    rationale: str


class AnthropicClientProtocol(Protocol):
    """Subset of the Anthropic SDK we depend on — keeps tests mockable."""

    def messages_create(self, **kwargs: Any) -> Any: ...


def _parse_vote(text: str) -> _ParsedVote:
    """Parse 'DECISION: X\\nRATIONALE: Y' — lenient to whitespace and casing."""
    decision = ""
    rationale = ""
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        upper = line.upper()
        if upper.startswith("DECISION:"):
            decision = line.split(":", 1)[1].strip().upper().split()[0] if ":" in line else ""
        elif upper.startswith("RATIONALE:"):
            rationale = line.split(":", 1)[1].strip() if ":" in line else ""
    return _ParsedVote(decision=decision, rationale=rationale)


def _call_persona(
    client: Any,
    persona: Persona,
    context: str,
    model: str,
    max_tokens: int = 400,
) -> CouncilVote:
    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        system=[
            {"type": "text", "text": persona.system_prompt,
             "cache_control": {"type": "ephemeral"}},
            {"type": "text", "text": COUNCIL_OUTPUT_CONTRACT,
             "cache_control": {"type": "ephemeral"}},
        ],
        messages=[{"role": "user", "content": context}],
    )
    text = response.content[0].text if response.content else ""
    parsed = _parse_vote(text)
    return CouncilVote(
        role=persona.role,
        decision=parsed.decision or "HOLD",
        rationale=parsed.rationale or "(empty)",
    )


def _aggregate_action(votes: list[CouncilVote]) -> Action:
    """Risk veto wins. Otherwise majority of {BUY, HOLD, SELL}; tie → HOLD."""
    risk = next((v for v in votes if v.role == "risk"), None)
    if risk and risk.decision == "VETO":
        return "HOLD"

    counts = {"BUY": 0, "HOLD": 0, "SELL": 0}
    for v in votes:
        if v.role == "risk":
            continue
        if v.decision in counts:
            counts[v.decision] += 1
    if not any(counts.values()):
        return "HOLD"
    return max(counts, key=lambda k: counts[k])  # type: ignore[return-value]


def _conviction_from_votes(votes: list[CouncilVote], mc: MCStats) -> float:
    """Conviction = blend of (1) council agreement with the winning side and
    (2) Monte Carlo probability of positive return."""
    winner = _aggregate_action(votes)
    if winner == "HOLD":
        return 0.0

    non_risk = [v for v in votes if v.role != "risk"]
    aligned = sum(1 for v in non_risk if v.decision == winner)
    council_pct = aligned / max(1, len(non_risk))
    mc_signal = mc.prob_positive if winner == "BUY" else (1 - mc.prob_positive)
    return float(max(0.0, min(1.0, 0.6 * council_pct + 0.4 * mc_signal)))


def _build_recommendation(
    scr: ScreenResult,
    mc: MCStats,
    votes: list[CouncilVote],
    sett: Settings,
) -> Recommendation:
    action = _aggregate_action(votes)
    conviction = _conviction_from_votes(votes, mc)
    size_pct = sett.max_position_pct * conviction
    target_return = max(0.03, mc.expected_return) if action == "BUY" else 0.0
    return Recommendation(
        ticker=scr.ticker,
        action=action,
        conviction=conviction,
        size_pct_nav=size_pct,
        entry=scr.last_price,
        stop_loss=round(scr.last_price * 0.95, 2),
        target=round(scr.last_price * (1 + target_return), 2),
        horizon_days=mc.horizon_days,
        rationale="; ".join(f"{v.role}={v.decision}" for v in votes),
        risk_flags=list(scr.flags),
        council_votes=votes,
    )


def run_anthropic_council(
    scr: ScreenResult,
    mc: MCStats,
    client: Any | None = None,
    sett: Settings | None = None,
) -> Recommendation:
    """Run the full 5-persona council against the Anthropic API.

    `client` must expose `.messages.create(...)` (the Anthropic SDK). When None,
    one is constructed from settings.
    """
    sett = sett or default_settings
    if client is None:
        from anthropic import Anthropic

        client = Anthropic(api_key=sett.anthropic_api_key)

    context = format_candidate_context(scr, mc)

    pre_risk_votes: list[CouncilVote] = []
    for persona in (QUANT, FUNDAMENTAL, TECHNICAL, MACRO):
        pre_risk_votes.append(
            _call_persona(client, persona, context, sett.model_deep)
        )

    risk_context = context + "\n\n" + format_votes_for_risk(pre_risk_votes)
    risk_vote = _call_persona(client, RISK, risk_context, sett.model_deep)

    all_votes = [*pre_risk_votes, risk_vote]
    assert {v.role for v in all_votes} == {p.role for p in ALL_PERSONAS}
    return _build_recommendation(scr, mc, all_votes, sett)
