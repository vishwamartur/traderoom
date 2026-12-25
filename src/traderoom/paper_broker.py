from dataclasses import dataclass
from .models import Position


@dataclass
class PaperBroker:
    cash: float

    def buy_option(
        self, symbol: str, quantity: int, price: float, stop: float, target: float
    ) -> Position:
        if quantity <= 0 or price <= 0:
            raise ValueError("quantity and price must be positive")
        cost = quantity * price
        if cost > self.cash:
            raise ValueError("Insufficient paper cash")
        self.cash -= cost
        return Position(symbol, "LONG", quantity, price, stop, target)

    def close_option(self, position: Position, price: float) -> float:
        if price < 0:
            raise ValueError("price cannot be negative")
        proceeds = position.quantity * price
        self.cash += proceeds
        return (price - position.entry_price) * position.quantity
