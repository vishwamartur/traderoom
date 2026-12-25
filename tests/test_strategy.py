import unittest
from traderoom.strategy import Strategy, StrategyConfig, candle_pattern, ema, adx, momentum_regime
from traderoom.models import SignalAction

def series(up=True, n=45):
    rows, price = [], 100.0
    for _ in range(n):
        close = price + (0.7 if up else -0.7)
        rows.append({"open": price, "high": max(price, close)+0.2,
                     "low": min(price, close)-0.2, "close": close, "volume": 100})
        price = close
    return rows

class StrategyTests(unittest.TestCase):
    def test_ema_seed(self):
        self.assertEqual(ema([1, 2, 3], 2)[0], 1.5)

    def test_bullish_engulfing(self):
        rows = [{"open":10,"high":10.2,"low":8.8,"close":9,"volume":100},
                {"open":8.9,"high":11.2,"low":8.7,"close":11,"volume":100}]
        self.assertEqual(candle_pattern(rows), "bullish_engulfing")

    def test_missing_data_fails_closed(self):
        self.assertEqual(Strategy().on_market_data({}).action, SignalAction.HOLD)

    def test_monotonic_data_does_not_fabricate_entry(self):
        up = series()
        signal = Strategy(StrategyConfig(require_volume=False)).on_market_data(
            {"1h":up,"15m":up,"5m":up})
        self.assertEqual(signal.action, SignalAction.HOLD)

    def test_sideways_market_is_rejected_by_momentum_gate(self):
        flat = [{"open":100,"high":100.5,"low":99.5,"close":100,"volume":100} for _ in range(45)]
        cfg = StrategyConfig()
        self.assertEqual(adx(flat, 14), 0.0)
        allowed, reason = momentum_regime(flat, cfg)
        self.assertFalse(allowed)
        self.assertIn("Sideways", reason)

    def test_time_exit(self):
        self.assertEqual(Strategy().early_exit_reason("CE", [], 24, 100, 95, 110),
                         "time_exit_24_bars")

if __name__ == "__main__":
    unittest.main()
