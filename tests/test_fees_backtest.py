import unittest
from traderoom.fees import FeeSchedule
from traderoom.backtest import Trade, evaluate_trades


class FeeBacktestTests(unittest.TestCase):
    def test_round_trip_fee_components(self):
        fees = FeeSchedule(
            brokerage_per_order=20, stt_sell_rate=0.0015,
            exchange_turnover_rate=0.0003553,
            sebi_turnover_rate=0.000001, stamp_buy_rate=0.00003,
        )
        result = fees.estimate_round_trip(600, 605, 30)
        self.assertAlmostEqual(result["brokerage"], 40)
        self.assertGreater(result["total"], result["brokerage"])

    def test_backtest_net_pnl_subtracts_fees(self):
        fees = FeeSchedule(brokerage_per_order=20)
        result = evaluate_trades([Trade(100, 105, 30)], fees)
        self.assertEqual(result["gross_pnl"], 150)
        self.assertAlmostEqual(result["net_pnl"], 102.8)


if __name__ == "__main__":
    unittest.main()
