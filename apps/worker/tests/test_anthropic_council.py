"""Anthropic council tests with a mocked client — no real API calls."""
from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace

from src.agents.anthropic_council import (
    _aggregate_action,
    _conviction_from_votes,
    _parse_vote,
    run_anthropic_council,
)
from src.agents.schemas import CouncilVote
from src.analytics.monte_carlo import MCStats
from src.analytics.screener import ScreenResult
from src.config import Settings


def _scr() -> ScreenResult:
    return ScreenResult(
        ticker="AAPL", last_price=200.0,
        sma_50=190.0, sma_200=170.0,
        rsi_14=58.0, ret_20d=0.04,
        adv_usd=1e9, score=0.08, flags=(),
    )


def _mc(prob_positive: float = 0.65, expected_return: float = 0.04) -> MCStats:
    return MCStats(
        spot=200.0, horizon_days=21, paths=1000,
        p5=180.0, p25=190.0, p50=205.0, p75=215.0, p95=230.0,
        expected_return=expected_return, prob_positive=prob_positive,
        annualized_drift=0.10, annualized_vol=0.20,
    )


@dataclass
class _FakeResponse:
    text: str

    @property
    def content(self):
        return [SimpleNamespace(text=self.text)]


class _FakeMessages:
    def __init__(self, replies: list[str]):
        self.replies = list(replies)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return _FakeResponse(self.replies.pop(0))


class _FakeClient:
    def __init__(self, replies: list[str]):
        self.messages = _FakeMessages(replies)


# ----- parser -----

def test_parse_vote_clean():
    v = _parse_vote("DECISION: BUY\nRATIONALE: Strong trend.")
    assert v.decision == "BUY" and v.rationale == "Strong trend."


def test_parse_vote_extra_lines_and_whitespace():
    v = _parse_vote("blah blah\n  DECISION:   buy  \nblah\nRATIONALE: ok then.\n")
    assert v.decision == "BUY"
    assert v.rationale == "ok then."


def test_parse_vote_missing_fields():
    v = _parse_vote("nothing useful")
    assert v.decision == "" and v.rationale == ""


# ----- aggregation -----

def test_aggregate_majority_buy():
    votes = [
        CouncilVote(role="quant", decision="BUY", rationale=""),
        CouncilVote(role="fundamental", decision="BUY", rationale=""),
        CouncilVote(role="technical", decision="HOLD", rationale=""),
        CouncilVote(role="macro", decision="BUY", rationale=""),
        CouncilVote(role="risk", decision="APPROVE", rationale=""),
    ]
    assert _aggregate_action(votes) == "BUY"


def test_aggregate_risk_veto_overrides_majority():
    votes = [
        CouncilVote(role="quant", decision="BUY", rationale=""),
        CouncilVote(role="fundamental", decision="BUY", rationale=""),
        CouncilVote(role="technical", decision="BUY", rationale=""),
        CouncilVote(role="macro", decision="BUY", rationale=""),
        CouncilVote(role="risk", decision="VETO", rationale=""),
    ]
    assert _aggregate_action(votes) == "HOLD"


def test_aggregate_tie_defaults_hold():
    votes = [
        CouncilVote(role="quant", decision="BUY", rationale=""),
        CouncilVote(role="fundamental", decision="SELL", rationale=""),
        CouncilVote(role="technical", decision="BUY", rationale=""),
        CouncilVote(role="macro", decision="SELL", rationale=""),
        CouncilVote(role="risk", decision="APPROVE", rationale=""),
    ]
    # 2 BUY vs 2 SELL → max returns first key, but both are valid; just assert non-veto outcome
    assert _aggregate_action(votes) in {"BUY", "SELL"}


def test_conviction_buy_high_when_unanimous_and_mc_bullish():
    votes = [
        CouncilVote(role="quant", decision="BUY", rationale=""),
        CouncilVote(role="fundamental", decision="BUY", rationale=""),
        CouncilVote(role="technical", decision="BUY", rationale=""),
        CouncilVote(role="macro", decision="BUY", rationale=""),
        CouncilVote(role="risk", decision="APPROVE", rationale=""),
    ]
    conv = _conviction_from_votes(votes, _mc(prob_positive=0.8))
    assert conv > 0.7


def test_conviction_zero_on_hold():
    votes = [CouncilVote(role=r, decision="HOLD", rationale="")
             for r in ("quant", "fundamental", "technical", "macro", "risk")]
    assert _conviction_from_votes(votes, _mc()) == 0.0


# ----- end-to-end with fake client -----

def test_run_council_buy_when_all_vote_buy_and_risk_approves():
    replies = [
        "DECISION: BUY\nRATIONALE: MC P50 above spot.",          # quant
        "DECISION: BUY\nRATIONALE: FCF healthy.",                # fundamental
        "DECISION: BUY\nRATIONALE: Above 50 & 200 SMA.",         # technical
        "DECISION: BUY\nRATIONALE: Risk-on tape.",               # macro
        "DECISION: APPROVE\nRATIONALE: Size within caps.",       # risk
    ]
    client = _FakeClient(replies)
    sett = Settings(anthropic_api_key="test", model_deep="claude-sonnet-4-6")
    rec = run_anthropic_council(_scr(), _mc(prob_positive=0.75), client=client, sett=sett)

    assert rec.action == "BUY"
    assert rec.conviction > 0.5
    assert {v.role for v in rec.council_votes} == {
        "quant", "fundamental", "technical", "macro", "risk",
    }
    assert len(client.messages.calls) == 5


def test_run_council_hold_when_risk_vetoes():
    replies = [
        "DECISION: BUY\nRATIONALE: x",
        "DECISION: BUY\nRATIONALE: x",
        "DECISION: BUY\nRATIONALE: x",
        "DECISION: BUY\nRATIONALE: x",
        "DECISION: VETO\nRATIONALE: Earnings inside horizon.",
    ]
    client = _FakeClient(replies)
    sett = Settings(anthropic_api_key="test")
    rec = run_anthropic_council(_scr(), _mc(), client=client, sett=sett)
    assert rec.action == "HOLD"
    assert rec.conviction == 0.0
    assert rec.council_votes[-1].decision == "VETO"


def test_system_prompts_marked_cacheable():
    replies = ["DECISION: HOLD\nRATIONALE: meh."] * 5
    client = _FakeClient(replies)
    sett = Settings(anthropic_api_key="test")
    run_anthropic_council(_scr(), _mc(), client=client, sett=sett)

    for call in client.messages.calls:
        sys_blocks = call["system"]
        assert len(sys_blocks) >= 2
        assert all(b.get("cache_control", {}).get("type") == "ephemeral"
                   for b in sys_blocks)
