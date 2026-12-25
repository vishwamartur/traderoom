from dataclasses import dataclass
from enum import Enum
from time import time


class Mode(str, Enum):
    PAPER = "PAPER"
    LIVE = "LIVE"


@dataclass(frozen=True)
class ExecutionConfig:
    mode: Mode = Mode.PAPER
    live_trading_enabled: bool = False
    kill_switch: bool = True
    max_quote_age_seconds: float = 2.0
    max_spread_fraction: float = 0.02
    max_order_value: float = 20_000.0


@dataclass(frozen=True)
class OrderIntent:
    symbol: str
    side: str
    quantity: int
    limit_price: float
    quote_timestamp: float
    bid: float
    ask: float
    client_order_id: str


def validate_order(intent: OrderIntent, config: ExecutionConfig,
                   now: float | None = None) -> None:
    """Fail-closed pre-trade validation. This function never sends an order."""
    current = time() if now is None else now
    if config.kill_switch:
        raise PermissionError("Kill switch is active")
    if config.mode is Mode.LIVE and not config.live_trading_enabled:
        raise PermissionError("Live trading is not explicitly enabled")
    if not intent.symbol or intent.side not in {"BUY", "SELL"}:
        raise ValueError("Invalid symbol or side")
    if intent.quantity <= 0 or intent.limit_price <= 0:
        raise ValueError("Quantity and limit price must be positive")
    if intent.bid <= 0 or intent.ask < intent.bid:
        raise ValueError("Invalid bid/ask")
    if current - intent.quote_timestamp > config.max_quote_age_seconds:
        raise ValueError("Quote is stale")
    if intent.quote_timestamp > current:
        raise ValueError("Quote timestamp is in the future")
    spread = (intent.ask - intent.bid) / ((intent.ask + intent.bid) / 2)
    if spread > config.max_spread_fraction:
        raise ValueError("Bid/ask spread exceeds configured limit")
    if intent.quantity * intent.limit_price > config.max_order_value:
        raise ValueError("Order value exceeds configured limit")
    if not intent.client_order_id:
        raise ValueError("client_order_id is required for idempotency")
