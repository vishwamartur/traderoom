from .models import OptionQuote, RiskConfig


def size_position(
    quote: OptionQuote,
    entry: float,
    stop: float,
    config: RiskConfig,
    available_capital: float | None = None,
) -> int:
    """Return quantity in units, always rounded down to whole lots."""
    quote.validate()
    if entry <= 0 or stop <= 0 or stop >= entry:
        raise ValueError("For long options, require 0 < stop < entry")
    if not 0 < config.risk_fraction <= 0.02:
        raise ValueError("risk_fraction must be in (0, 2%]")
    if not 0 < config.daily_loss_fraction <= 0.05:
        raise ValueError("daily_loss_fraction must be in (0, 5%]")
    if config.max_lots < 1:
        return 0

    capital = config.capital if available_capital is None else min(
        config.capital, available_capital
    )
    risk_budget = config.capital * config.risk_fraction
    risk_per_lot = (entry - stop) * quote.lot_size
    cost_per_lot = entry * quote.lot_size
    if risk_per_lot <= 0 or cost_per_lot <= 0:
        return 0

    by_risk = int(risk_budget // risk_per_lot)
    by_capital = int(capital // cost_per_lot)
    lots = max(0, min(by_risk, by_capital, config.max_lots))
    return lots * quote.lot_size


def daily_loss_limit_hit(realized_pnl: float, config: RiskConfig) -> bool:
    return realized_pnl <= -(config.capital * config.daily_loss_fraction)
