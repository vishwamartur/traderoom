import unittest

from traderoom.models import OptionQuote, RiskConfig
from traderoom.risk import daily_loss_limit_hit, size_position


class RiskTests(unittest.TestCase):
    def test_position_is_whole_lots_and_risk_limited(self):
        quote = OptionQuote("BANKNIFTY_TEST_CE", "CE", 99, 101, 30)
        config = RiskConfig(capital=20_000, risk_fraction=0.01, max_lots=5)
        qty = size_position(quote, entry=100, stop=90, config=config)
        self.assertEqual(qty % 30, 0)
        self.assertLessEqual(qty * (100 - 90), 200)

    def test_insufficient_capital_returns_zero(self):
        quote = OptionQuote("BANKNIFTY_TEST_CE", "CE", 999, 1001, 30)
        self.assertEqual(
            size_position(quote, 1000, 900, RiskConfig(capital=20_000)),
            0,
        )

    def test_daily_loss_limit(self):
        config = RiskConfig(capital=20_000, daily_loss_fraction=0.02)
        self.assertFalse(daily_loss_limit_hit(-399, config))
        self.assertTrue(daily_loss_limit_hit(-400, config))


if __name__ == "__main__":
    unittest.main()
