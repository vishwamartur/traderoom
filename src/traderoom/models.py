from dataclasses import dataclass
from enum import Enum


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class SignalAction(str, Enum):
    HOLD = "HOLD"
    BUY_CE = "BUY_CE"
    BUY_PE = "BUY_PE"
    EXIT = "EXIT"


@dataclass(frozen=True)
class Signal:
    action: SignalAction
    reason: str = "No configured strategy signal"
    entry_trigger: float | None = None
    stop_price: float | None = None
    target_price: float | None = None
    pattern: str | None = None
    max_holding_bars: int | None = None


@dataclass(frozen=True)
class OptionQuote:
    symbol: str
    side: str
    bid: float
    ask: float
    lot_size: int

    @property
    def mid(self) -> float:
        return (self.bid + self.ask) / 2

    def validate(self) -> None:
        if self.bid < 0 or self.ask < self.bid:
            raise ValueError("Invalid option quote")
        if self.lot_size <= 0:
            raise ValueError("lot_size must come from current instrument master")


@dataclass(frozen=True)
class RiskConfig:
    capital: float = 20_000.0
    risk_fraction: float = 0.01
    daily_loss_fraction: float = 0.02
    max_lots: int = 1


@dataclass
class Position:
    symbol: str
    side: str
    quantity: int
    entry_price: float
    stop_price: float
    target_price: float

    def unrealized_pnl(self, mark: float) -> float:
        return (mark - self.entry_price) * self.quantity
