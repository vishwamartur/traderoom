from dataclasses import dataclass
from typing import Iterable
from .fees import FeeSchedule


@dataclass(frozen=True)
class Trade:
    entry: float
    exit: float
    quantity: int


def evaluate_trades(trades: Iterable[Trade], fees: FeeSchedule) -> dict[str, float]:
    gross = 0.0
    total_fees = 0.0
    count = 0
    wins = 0
    for trade in trades:
        if trade.entry <= 0 or trade.exit < 0 or trade.quantity <= 0:
            raise ValueError("Invalid trade")
        count += 1
        pnl = (trade.exit - trade.entry) * trade.quantity
        charge = fees.estimate_round_trip(
            trade.entry, trade.exit, trade.quantity
        )["total"]
        gross += pnl
        total_fees += charge
        if pnl - charge > 0:
            wins += 1
    net = gross - total_fees
    return {
        "trades": float(count),
        "gross_pnl": gross,
        "fees": total_fees,
        "net_pnl": net,
        "win_rate_after_fees": (wins / count) if count else 0.0,
    }
