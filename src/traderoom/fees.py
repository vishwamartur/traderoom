from dataclasses import dataclass


@dataclass(frozen=True)
class FeeSchedule:
    """Broker/exchange fee inputs; populate from current contract-note rules.

    Rates are fractions, e.g. 0.0015 means 0.15%. Brokerage is per executed
    order. GST applies to brokerage + exchange + SEBI charges in this model.
    """
    brokerage_per_order: float = 0.0
    stt_sell_rate: float = 0.0
    exchange_turnover_rate: float = 0.0
    sebi_turnover_rate: float = 0.0
    stamp_buy_rate: float = 0.0
    gst_rate: float = 0.18

    def estimate_round_trip(self, buy_price: float, sell_price: float,
                            quantity: int) -> dict[str, float]:
        if min(buy_price, sell_price, quantity) < 0:
            raise ValueError("prices and quantity cannot be negative")
        buy_value = buy_price * quantity
        sell_value = sell_price * quantity
        brokerage = 2 * self.brokerage_per_order
        stt = sell_value * self.stt_sell_rate
        exchange = (buy_value + sell_value) * self.exchange_turnover_rate
        sebi = (buy_value + sell_value) * self.sebi_turnover_rate
        stamp = buy_value * self.stamp_buy_rate
        gst = (brokerage + exchange + sebi) * self.gst_rate
        total = brokerage + stt + exchange + sebi + stamp + gst
        return {
            "brokerage": brokerage, "stt": stt, "exchange": exchange,
            "sebi": sebi, "stamp": stamp, "gst": gst, "total": total,
        }
