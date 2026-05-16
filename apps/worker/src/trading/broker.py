"""Alpaca broker wrapper with paper/live toggle and a no-op DRY_RUN client."""
from __future__ import annotations

from dataclasses import dataclass

from src.config import TradingMode, settings


@dataclass
class SubmittedOrder:
    broker_order_id: str | None
    ticker: str
    side: str
    qty: int
    limit_price: float | None
    status: str


class Broker:
    """Real Alpaca client (paper or live) selected by `TRADING_MODE`."""

    def __init__(self, mode: TradingMode | None = None):
        self.mode = mode or settings.trading_mode
        self._client = None  # lazy: avoid importing alpaca-py at unit-test time

    def _ensure(self):
        if self._client is not None:
            return
        from alpaca.trading.client import TradingClient

        if self.mode == TradingMode.PAPER:
            key, secret, paper = settings.alpaca_api_key_paper, settings.alpaca_secret_paper, True
        else:
            key, secret, paper = settings.alpaca_api_key_live, settings.alpaca_secret_live, False
        if not key or not secret:
            raise RuntimeError(f"Alpaca credentials missing for mode={self.mode}")
        self._client = TradingClient(key, secret, paper=paper)

    def submit(self, ticker: str, side: str, qty: int, limit_price: float | None = None) -> SubmittedOrder:
        from alpaca.trading.enums import OrderSide, TimeInForce
        from alpaca.trading.requests import LimitOrderRequest, MarketOrderRequest

        self._ensure()
        side_enum = OrderSide.BUY if side.upper() == "BUY" else OrderSide.SELL
        if limit_price is not None:
            req = LimitOrderRequest(
                symbol=ticker, qty=qty, side=side_enum,
                time_in_force=TimeInForce.DAY, limit_price=limit_price,
            )
        else:
            req = MarketOrderRequest(
                symbol=ticker, qty=qty, side=side_enum, time_in_force=TimeInForce.DAY,
            )
        order = self._client.submit_order(req)
        return SubmittedOrder(
            broker_order_id=str(order.id),
            ticker=ticker, side=side, qty=qty, limit_price=limit_price,
            status=str(order.status),
        )


class DryRunBroker:
    """No-op broker used in DRY_RUN mode and tests."""

    mode = TradingMode.DRY_RUN

    def submit(self, ticker: str, side: str, qty: int, limit_price: float | None = None) -> SubmittedOrder:
        return SubmittedOrder(
            broker_order_id=None,
            ticker=ticker, side=side, qty=qty, limit_price=limit_price,
            status="DRY_RUN",
        )


def make_broker() -> Broker | DryRunBroker:
    return DryRunBroker() if settings.trading_mode == TradingMode.DRY_RUN else Broker()
