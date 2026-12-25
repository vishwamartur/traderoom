from .models import Signal, SignalAction


class Strategy:
    """Interface for the reverse-engineered strategy.

    Deliberately emits HOLD until the exact observed rules are configured.
    No entry/exit conditions are fabricated.
    """

    name = "unconfigured-traderoom-strategy"

    def on_market_data(self, market_snapshot: dict) -> Signal:
        return Signal(
            action=SignalAction.HOLD,
            reason="Strategy rules not configured; trading disabled",
        )
