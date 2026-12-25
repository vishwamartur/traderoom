from .models import Signal


class Strategy:
    """Interface for the reverse-engineered strategy.

    Deliberately emits HOLD until the exact observed rules are configured.
    Replace this only with rules supported by the user's source observations
    and validated against historical data.
    """

    name = "unconfigured-traderoom-strategy"

    def on_market_data(self, market_snapshot: dict) -> Signal:
        return Signal(
            action=__import__("traderoom.models", fromlist=["SignalAction"]).SignalAction.HOLD,
            reason="Strategy rules not configured; trading disabled",
        )
