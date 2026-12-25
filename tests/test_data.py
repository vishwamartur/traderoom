import tempfile
import unittest
from pathlib import Path

from traderoom.data import DataValidationError, load_candles, load_option_candles


HEADER = "timestamp,open,high,low,close,volume\n"


def write_csv(body):
    handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8")
    handle.write(body)
    handle.close()
    return Path(handle.name)


class HistoricalDataTests(unittest.TestCase):
    def test_loads_ist_naive_timestamps_and_normalizes(self):
        path = write_csv(HEADER + "2026-01-05T09:15:00,100,102,99,101,500\n"
                          "2026-01-05T09:20:00,101,103,100,102,600\n")
        try:
            rows = load_candles(path, interval_minutes=5)
            self.assertEqual(rows[0]["timestamp"], "2026-01-05T09:15:00+05:30")
            self.assertEqual(rows[1]["close"], 102.0)
        finally:
            path.unlink()

    def test_rejects_duplicate_timestamp(self):
        path = write_csv(HEADER + "2026-01-05T09:15:00,100,102,99,101,500\n"
                          "2026-01-05T09:15:00,101,103,100,102,600\n")
        try:
            with self.assertRaisesRegex(DataValidationError, "duplicate"):
                load_candles(path, interval_minutes=5)
        finally:
            path.unlink()

    def test_rejects_out_of_order_timestamp(self):
        path = write_csv(HEADER + "2026-01-05T09:20:00,100,102,99,101,500\n"
                          "2026-01-05T09:15:00,101,103,100,102,600\n")
        try:
            with self.assertRaisesRegex(DataValidationError, "out-of-order"):
                load_candles(path, interval_minutes=5)
        finally:
            path.unlink()

    def test_rejects_invalid_ohlc(self):
        path = write_csv(HEADER + "2026-01-05T09:15:00,100,98,99,101,500\n")
        try:
            with self.assertRaisesRegex(DataValidationError, "invalid OHLCV"):
                load_candles(path, interval_minutes=5)
        finally:
            path.unlink()

    def test_option_loader_requires_contract_and_valid_quotes(self):
        body = HEADER.replace("volume", "volume,symbol,expiry,strike,option_type,bid,ask")
        path = write_csv(body + "2026-01-05T09:15:00,100,102,99,101,500,BANKNIFTY,2026-01-29,50000,ce,120,121\n")
        try:
            rows = load_option_candles(path, interval_minutes=5)
            self.assertEqual(rows[0]["option_type"], "CE")
            self.assertEqual(rows[0]["ask"], 121.0)
        finally:
            path.unlink()


if __name__ == "__main__":
    unittest.main()
