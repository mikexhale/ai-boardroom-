from src.config import settings
from src.trading.sizing import fixed_fractional_size, kelly_capped_pct


def test_fixed_fractional_basic():
    qty = fixed_fractional_size(nav=500_000, price=200.0, risk_pct=0.02)
    assert qty == 50  # 500k * 0.02 / 200


def test_fixed_fractional_zero_price():
    assert fixed_fractional_size(nav=500_000, price=0.0) == 0


def test_kelly_zero_when_no_edge():
    assert kelly_capped_pct(edge=0.0, win_prob=0.6) == 0.0


def test_kelly_capped_at_max_position():
    # Huge edge → uncapped Kelly would blow up. Must respect max_position_pct.
    f = kelly_capped_pct(edge=10.0, win_prob=0.95, cap=settings.max_position_pct)
    assert f <= settings.max_position_pct


def test_kelly_in_unit_range():
    f = kelly_capped_pct(edge=0.05, win_prob=0.6)
    assert 0.0 <= f <= 1.0
