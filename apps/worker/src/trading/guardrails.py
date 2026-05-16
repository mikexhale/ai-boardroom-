"""Pre-trade rule engine. Every order must pass `check()` or be rejected."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from src.config import settings

Side = Literal["BUY", "SELL"]


@dataclass(frozen=True)
class PortfolioSnapshot:
    nav: float
    cash: float
    positions: dict[str, float]                # ticker -> market value
    sector_exposure: dict[str, float]          # sector -> market value
    realized_pnl_today: float
    restricted_tickers: frozenset[str] = frozenset()
    earnings_blackout_tickers: frozenset[str] = frozenset()
    kill_switch_active: bool = False


@dataclass
class GuardrailResult:
    allowed: bool
    reasons: list[str] = field(default_factory=list)

    def deny(self, reason: str) -> GuardrailResult:
        return GuardrailResult(allowed=False, reasons=[*self.reasons, reason])


def check(
    *,
    ticker: str,
    side: Side,
    qty: int,
    price: float,
    sector: str,
    snap: PortfolioSnapshot,
) -> GuardrailResult:
    res = GuardrailResult(allowed=True)

    if snap.kill_switch_active or settings.kill_switch:
        return res.deny("kill_switch_active")

    if qty <= 0 or price <= 0:
        return res.deny("non_positive_qty_or_price")

    if price < settings.min_price:
        return res.deny(f"price_below_min ({price} < {settings.min_price})")

    if ticker in snap.restricted_tickers:
        return res.deny("restricted_list")

    if ticker in snap.earnings_blackout_tickers:
        return res.deny("earnings_blackout")

    # Daily-loss circuit breaker — only blocks NEW entries (BUYs), allows trims.
    if side == "BUY" and snap.realized_pnl_today / snap.nav <= -settings.daily_loss_halt_pct:
        return res.deny("daily_loss_circuit_breaker")

    order_notional = qty * price

    if side == "BUY" and order_notional > snap.cash:
        return res.deny("insufficient_cash")

    # Position and sector caps only constrain trades that INCREASE exposure.
    # Long-only: BUY adds exposure, SELL reduces it. (Shorts will need
    # different logic when we add them.)
    if side == "BUY":
        new_pos = snap.positions.get(ticker, 0.0) + order_notional
        if abs(new_pos) / snap.nav > settings.max_position_pct:
            return res.deny(f"position_cap_exceeded (>{settings.max_position_pct:.0%} NAV)")

        new_sector = snap.sector_exposure.get(sector, 0.0) + order_notional
        if new_sector / snap.nav > settings.max_sector_pct:
            return res.deny(f"sector_cap_exceeded ({sector} >{settings.max_sector_pct:.0%} NAV)")

    return res
