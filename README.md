# TradeRoom — BANKNIFTY automation framework

This repository is being built as a safe automation harness for the user's reverse-engineered trading-room strategy.

## Current status
- Paper-trading execution only.
- Risk checks, position sizing, trade ledger, and a strategy interface are provided.
- **The reverse-engineered entry/exit rules are not yet encoded.** The prior strategy discussion was not available in the current project context, and this repository was empty when inspected. No indicators or signals have been invented.
- Live broker order placement is deliberately disabled until the exact strategy rules, broker, instrument-selection rules, and paper-test results are confirmed.

## Run
```bash
python -m unittest discover -s tests -v
python -m traderoom
```

## Safety defaults
- Paper mode only.
- One open position at a time.
- Max risk per trade: 1% of configured capital.
- Daily loss limit: 2% of configured capital.
- No averaging down, martingale, or unattended live orders.
- Position size is constrained by both risk budget and available capital.

## BANKNIFTY option P&L
For a long option, gross P&L = (exit premium - entry premium) × quantity.
Quantity = lots × exchange lot size. The exchange lot size must be loaded from current instrument master data; do not hardcode an assumed lot size.

## Next implementation gate
Add the exact reverse-engineered rules (timeframe, indicators/thresholds, CE/PE selection, entry trigger, stop, target/trailing logic, time filters) and the intended broker adapter. Then backtest with historical option-premium data including realistic brokerage, STT, exchange charges, GST, stamp duty, spread, and slippage. Paper trade before enabling live execution.

This software is an engineering prototype, not investment advice or a profitability guarantee.


## Added execution and research infrastructure
- Configurable round-trip fee estimator (brokerage, STT, exchange, SEBI, stamp duty, GST); rates are deliberately supplied by configuration and must be checked against the broker's current contract note.
- Fail-closed order-intent validation: kill switch, explicit live-enable gate, quote freshness, spread cap, order-value cap, and client order ID requirement.
- Trade-list backtest accounting that subtracts configured round-trip fees.
- GitHub Actions unit-test workflow.

These are infrastructure components only. There is no broker adapter, market-data feed, historical BANKNIFTY dataset, or encoded TradeRoom signal strategy yet. The system remains paper-only.
