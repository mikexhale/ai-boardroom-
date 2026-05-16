from src.config import settings
from src.trading.guardrails import PortfolioSnapshot, check


def _snap(**kw) -> PortfolioSnapshot:
    base = dict(
        nav=500_000.0, cash=500_000.0, positions={}, sector_exposure={},
        realized_pnl_today=0.0,
    )
    base.update(kw)
    return PortfolioSnapshot(**base)


def test_allows_clean_buy():
    r = check(ticker="AAPL", side="BUY", qty=10, price=200.0,
              sector="TECH", snap=_snap())
    assert r.allowed


def test_kill_switch_blocks():
    r = check(ticker="AAPL", side="BUY", qty=10, price=200.0,
              sector="TECH", snap=_snap(kill_switch_active=True))
    assert not r.allowed and "kill_switch_active" in r.reasons


def test_restricted_blocks():
    r = check(ticker="XYZ", side="BUY", qty=10, price=200.0,
              sector="TECH", snap=_snap(restricted_tickers=frozenset({"XYZ"})))
    assert not r.allowed and "restricted_list" in r.reasons


def test_min_price():
    r = check(ticker="AAPL", side="BUY", qty=10, price=2.0,
              sector="TECH", snap=_snap())
    assert not r.allowed
    assert any("price_below_min" in x for x in r.reasons)


def test_position_cap():
    # 30k position on 500k NAV at 5% cap = max 25k. 30k must be rejected.
    r = check(ticker="AAPL", side="BUY", qty=150, price=200.0,
              sector="TECH", snap=_snap())
    assert not r.allowed
    assert any("position_cap" in x for x in r.reasons)


def test_sector_cap():
    # Sector at 120k; BUY of 20k → 140k = 28% > 25% cap.
    # Single-position notional of 20k is under the 5% (=25k) position cap so
    # we isolate the sector-cap rule.
    r = check(ticker="MSFT", side="BUY", qty=100, price=200.0,
              sector="TECH", snap=_snap(sector_exposure={"TECH": 120_000.0}))
    assert not r.allowed
    assert any("sector_cap" in x for x in r.reasons)


def test_daily_loss_circuit_breaker():
    snap = _snap(realized_pnl_today=-15_000.0)  # -3% NAV, exceeds -2% halt
    r = check(ticker="AAPL", side="BUY", qty=10, price=200.0,
              sector="TECH", snap=snap)
    assert not r.allowed and "daily_loss_circuit_breaker" in r.reasons


def test_daily_loss_does_not_block_sells():
    snap = _snap(realized_pnl_today=-15_000.0, positions={"AAPL": 50_000.0})
    r = check(ticker="AAPL", side="SELL", qty=10, price=200.0,
              sector="TECH", snap=snap)
    assert r.allowed


def test_insufficient_cash():
    r = check(ticker="AAPL", side="BUY", qty=10_000, price=200.0,
              sector="TECH", snap=_snap(cash=1_000.0))
    assert not r.allowed and "insufficient_cash" in r.reasons


def test_earnings_blackout():
    r = check(ticker="AAPL", side="BUY", qty=10, price=200.0,
              sector="TECH",
              snap=_snap(earnings_blackout_tickers=frozenset({"AAPL"})))
    assert not r.allowed and "earnings_blackout" in r.reasons


def test_settings_global_kill_switch(monkeypatch):
    monkeypatch.setattr(settings, "kill_switch", True)
    r = check(ticker="AAPL", side="BUY", qty=10, price=200.0,
              sector="TECH", snap=_snap())
    assert not r.allowed
    monkeypatch.setattr(settings, "kill_switch", False)
