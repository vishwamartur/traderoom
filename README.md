# TradeRoom — BANKNIFTY automation framework

Paper-first implementation of a reconstructed Mayank Singh / trading-room EMA 9/15 approach. These are research hypotheses from prior observations, not independently verified rules or a profitability claim.

## Encoded baseline v1
- 1H trend: EMA 9 above EMA 15 and both rising for long; inverse for short.
- **Momentum gate (15M):** ADX(14) must be at least 20 AND absolute EMA9-EMA15 separation must be at least 0.15 × ATR(14). If either test fails, classify the market as weak/sideways and return HOLD; no candle setup can override this gate.
- 15M setup: EMA alignment with 1H direction and recent pullback touching EMA 9.
- 5M confirmation: bullish/bearish pin bar, engulfing, or strong-body candle; volume at least 80% of prior 20-bar average; close beyond previous candle high/low and in upper/lower 30% of its range.
- Entry trigger: signal-candle high for long or low for short. Execution must wait for a subsequent quote/trade to cross the trigger; no assumed fill at trigger.
- Stop: farther protective level of recent 5M swing extreme and 1.2 × 5M ATR(14) from trigger.
- Target: fixed 2R.
- Baseline early exits: 5M close through EMA 9 against position, or after 24 completed 5M bars.
- Experiments kept disabled: 50% partial at 1R, breakeven stop, EMA 15 trailing. Test separately.

The ADX and EMA-separation thresholds are provisional engineering defaults, not verified Mayank rules. Tune only on training data and validate on untouched chronological periods. These timeframes, volume threshold, ATR stop and 24-bar exit are explicit research defaults recovered from prior notes and still need comparison with original recordings. No numeric 30-degree EMA slope is used because chart angle is scale/zoom dependent.

## Input contract
Strategy.on_market_data() accepts a dict with 1h, 15m and 5m arrays. Each array is oldest-first OHLCV dictionaries. Pass completed candles only. It returns HOLD or a CE/PE setup with trigger, stop, target and pattern; it never places orders.

## Important limitations
- Paper execution only; live orders remain disabled.
- Signals are based on the underlying index. This code does not select option contracts or convert index levels into option-premium stops/targets.
- No broker adapter, live feed, verified historical option dataset, or Mayank live-session evidence archive is connected.
- Before claiming results, backtest synchronized index and option bid/ask history with next-bar breakout fills, gaps, spread, slippage, brokerage, STT, exchange fees, SEBI fees, GST and stamp duty.
- Compare early-exit variants independently; use chronological holdouts and walk-forward folds.

## Risk defaults
Capital ₹20,000; risk 1% per trade; daily loss cap 2%; maximum one lot by default. Lot size must come from the current instrument master. No averaging down, martingale or unattended live orders.

## Run
PYTHONPATH=src python -m unittest discover -s tests -v

Engineering research prototype only, not investment advice or a profitability guarantee.


## Historical data ingestion (new)
- `traderoom.data.load_candles(path, interval_minutes=...)` loads normalized OHLCV CSV.
- Required headers: `timestamp,open,high,low,close,volume`.
- Naive timestamps are interpreted as Asia/Kolkata; timezone-aware timestamps are converted to Asia/Kolkata.
- Rows must be strictly chronological, unique, finite, valid OHLC and spaced by a multiple of the selected interval. The loader rejects bad rows instead of sorting or repairing them silently.
- `load_option_candles` additionally requires `symbol,expiry,strike,option_type,bid,ask`; bid/ask are validated and CE/PE normalized.
- The loader does not infer missing candles, exchange sessions, expiry calendars, lot sizes, or contract rolls. Those require the historical instrument master and explicit data-vendor conventions.
- No market data is bundled and no performance result is claimed. Next step is to add provider-specific adapters and synchronized index/option joins after the user chooses a data source.
