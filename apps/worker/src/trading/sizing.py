"""Position sizing: fixed-fractional with a Kelly cap."""
from __future__ import annotations

from src.config import settings


def fixed_fractional_size(
    nav: float,
    price: float,
    risk_pct: float = 0.02,
) -> int:
    """Number of shares such that the dollar exposure is ~risk_pct of NAV."""
    if price <= 0:
        return 0
    dollars = nav * risk_pct
    return max(0, int(dollars // price))


def kelly_capped_pct(
    edge: float,
    win_prob: float,
    cap: float | None = None,
) -> float:
    """Fractional Kelly capped at MAX_POSITION_PCT.

    edge: expected fractional return per trade (e.g. 0.04 for +4%)
    win_prob: probability the trade is profitable (0..1)
    """
    cap = cap if cap is not None else settings.max_position_pct
    if edge <= 0 or win_prob <= 0 or win_prob >= 1:
        return 0.0
    loss_prob = 1 - win_prob
    # Half-Kelly for safety.
    f = 0.5 * (win_prob - loss_prob / max(edge, 1e-6))
    return max(0.0, min(cap, f))
