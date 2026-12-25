from .models import RiskConfig
from .strategy import Strategy


def main() -> None:
    strategy = Strategy()
    config = RiskConfig()
    print("TradeRoom — PAPER MODE")
    print(f"Strategy: {strategy.name}")
    print(f"Configured capital: ₹{config.capital:,.2f}")
    print("Status: HOLD — strategy rules not yet configured; no orders sent.")


if __name__ == "__main__":
    main()
