from src.agents.council import _stub_recommendation
from src.agents.schemas import Recommendation
from src.analytics.monte_carlo import MCStats
from src.analytics.screener import ScreenResult


def _scr(price: float = 200.0) -> ScreenResult:
    return ScreenResult(
        ticker="AAPL", last_price=price,
        sma_50=price * 0.95, sma_200=price * 0.85,
        rsi_14=55.0, ret_20d=0.03,
        adv_usd=1e9, score=0.05, flags=(),
    )


def _mc(prob_positive: float = 0.6, expected_return: float = 0.04) -> MCStats:
    return MCStats(
        spot=200.0, horizon_days=21, paths=1000,
        p5=180.0, p25=190.0, p50=200.0, p75=210.0, p95=225.0,
        expected_return=expected_return, prob_positive=prob_positive,
        annualized_drift=0.10, annualized_vol=0.20,
    )


def test_stub_buys_when_bullish():
    rec = _stub_recommendation(_scr(), _mc())
    assert isinstance(rec, Recommendation)
    assert rec.action == "BUY"
    assert rec.stop_loss < rec.entry < rec.target


def test_stub_holds_when_neutral():
    rec = _stub_recommendation(_scr(), _mc(prob_positive=0.5, expected_return=0.0))
    assert rec.action == "HOLD"


def test_stub_includes_all_personas():
    rec = _stub_recommendation(_scr(), _mc())
    roles = {v.role for v in rec.council_votes}
    assert roles == {"quant", "fundamental", "technical", "macro", "risk"}
