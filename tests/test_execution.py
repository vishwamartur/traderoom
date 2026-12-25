import unittest
from traderoom.execution import (
    ExecutionConfig, Mode, OrderIntent, validate_order
)


class ExecutionTests(unittest.TestCase):
    def setUp(self):
        self.intent = OrderIntent(
            symbol="BANKNIFTY_TEST_CE", side="BUY", quantity=30,
            limit_price=100, quote_timestamp=1000, bid=99, ask=100,
            client_order_id="test-001",
        )

    def test_paper_order_passes_when_safeguards_clear(self):
        config = ExecutionConfig(
            mode=Mode.PAPER, kill_switch=False, max_order_value=5000
        )
        validate_order(self.intent, config, now=1001)

    def test_kill_switch_blocks_order(self):
        with self.assertRaises(PermissionError):
            validate_order(self.intent, ExecutionConfig(), now=1001)

    def test_stale_quote_blocks_order(self):
        config = ExecutionConfig(
            kill_switch=False, max_quote_age_seconds=1, max_order_value=5000
        )
        with self.assertRaises(ValueError):
            validate_order(self.intent, config, now=1002)

    def test_live_mode_requires_explicit_enablement(self):
        config = ExecutionConfig(
            mode=Mode.LIVE, live_trading_enabled=False, kill_switch=False,
            max_order_value=5000,
        )
        with self.assertRaises(PermissionError):
            validate_order(self.intent, config, now=1001)


if __name__ == "__main__":
    unittest.main()
