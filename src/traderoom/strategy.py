"""Paper-only multi-timeframe EMA 9/15 strategy."""
from dataclasses import dataclass
from math import isfinite
from typing import Any, Sequence
from .models import Signal, SignalAction


@dataclass(frozen=True)
class StrategyConfig:
    fast_ema: int = 9
    slow_ema: int = 15
    atr_period: int = 14
    swing_lookback: int = 5
    volume_lookback: int = 20
    volume_floor: float = 0.80
    atr_stop_multiple: float = 1.20
    reward_risk: float = 2.0
    max_holding_bars: int = 24
    require_volume: bool = True
    momentum_adx_period: int = 14
    minimum_adx: float = 20.0
    minimum_ema_spread_atr: float = 0.15


def ema(values: Sequence[float], period: int) -> list[float]:
    if period < 1 or len(values) < period:
        return []
    alpha = 2.0 / (period + 1)
    out = [sum(values[:period]) / period]
    for value in values[period:]:
        out.append(alpha * value + (1 - alpha) * out[-1])
    return out


def _valid(rows: Sequence[dict[str, Any]], minimum: int) -> bool:
    if len(rows) < minimum:
        return False
    for c in rows:
        try:
            o, h, l, cl = (float(c[k]) for k in ("open", "high", "low", "close"))
            v = float(c.get("volume", 0))
        except (KeyError, TypeError, ValueError):
            return False
        if not all(isfinite(x) for x in (o, h, l, cl, v)):
            return False
        if l <= 0 or h < max(o, cl) or l > min(o, cl) or v < 0:
            return False
    return True


def atr(rows: Sequence[dict[str, Any]], period: int) -> float | None:
    if len(rows) < period + 1:
        return None
    tr = []
    for i in range(1, len(rows)):
        c, p = rows[i], rows[i - 1]
        tr.append(max(float(c["high"]) - float(c["low"]),
                      abs(float(c["high"]) - float(p["close"])),
                      abs(float(c["low"]) - float(p["close"]))))
    return sum(tr[-period:]) / period


def adx(rows: Sequence[dict[str, Any]], period: int = 14) -> float | None:
    if period < 2 or len(rows) < 2 * period + 1:
        return None
    plus_dm, minus_dm, trs = [], [], []
    for i in range(1, len(rows)):
        c, p = rows[i], rows[i - 1]
        up = float(c['high']) - float(p['high'])
        down = float(p['low']) - float(c['low'])
        plus_dm.append(up if up > down and up > 0 else 0.0)
        minus_dm.append(down if down > up and down > 0 else 0.0)
        trs.append(max(float(c['high'])-float(c['low']), abs(float(c['high'])-float(p['close'])), abs(float(c['low'])-float(p['close']))))
    dx = []
    for end in range(period - 1, len(trs)):
        start = end - period + 1
        tr = sum(trs[start:end+1])
        if tr <= 0:
            dx.append(0.0)
            continue
        pdi = 100.0 * sum(plus_dm[start:end+1]) / tr
        mdi = 100.0 * sum(minus_dm[start:end+1]) / tr
        total = pdi + mdi
        dx.append(0.0 if total == 0 else 100.0 * abs(pdi-mdi) / total)
    return sum(dx[-period:]) / period if len(dx) >= period else None

def momentum_regime(rows: Sequence[dict[str, Any]], cfg: StrategyConfig) -> tuple[bool, str]:
    strength, volatility, pair = adx(rows, cfg.momentum_adx_period), atr(rows, cfg.atr_period), _ema_pair(rows, cfg)
    if strength is None or volatility is None or pair is None or volatility <= 0:
        return False, 'Insufficient data for momentum filter'
    fast, _, slow, _ = pair
    separation = abs(fast - slow) / volatility
    if strength < cfg.minimum_adx:
        return False, f'Sideways/weak trend: ADX {strength:.1f} below {cfg.minimum_adx:.1f}'
    if separation < cfg.minimum_ema_spread_atr:
        return False, f'Low momentum: EMA spread/ATR {separation:.2f} below {cfg.minimum_ema_spread_atr:.2f}'
    return True, f'Momentum confirmed: ADX {strength:.1f}, EMA spread/ATR {separation:.2f}'

def candle_pattern(rows: Sequence[dict[str, Any]]) -> str | None:
    if len(rows) < 2:
        return None
    c, p = rows[-1], rows[-2]
    o, h, l, cl = (float(c[k]) for k in ("open", "high", "low", "close"))
    po, pc = float(p["open"]), float(p["close"])
    span = h - l
    if span <= 0:
        return None
    body = abs(cl - o)
    upper, lower = h - max(o, cl), min(o, cl) - l
    if cl > o and lower >= 2 * max(body, 1e-9) and upper <= span * .25:
        return "bullish_pin"
    if cl < o and upper >= 2 * max(body, 1e-9) and lower <= span * .25:
        return "bearish_pin"
    if cl > o and pc < po and o <= pc and cl >= po:
        return "bullish_engulfing"
    if cl < o and pc > po and o >= pc and cl <= po:
        return "bearish_engulfing"
    if body / span >= .75 and cl != o:
        return "bullish_strong" if cl > o else "bearish_strong"
    return None


def _ema_pair(rows, cfg):
    closes = [float(c["close"]) for c in rows]
    fast, slow = ema(closes, cfg.fast_ema), ema(closes, cfg.slow_ema)
    if len(fast) < 2 or len(slow) < 2:
        return None
    return fast[-1], fast[-2], slow[-1], slow[-2]


def _trend(rows, cfg):
    pair = _ema_pair(rows, cfg)
    if not pair:
        return None
    f, fp, s, sp = pair
    if f > s and f > fp and s > sp:
        return "long"
    if f < s and f < fp and s < sp:
        return "short"
    return None


def _pullback(rows, direction, cfg):
    pair = _ema_pair(rows, cfg)
    if not pair:
        return False
    f, _, s, _ = pair
    aligned = f > s if direction == "long" else f < s
    recent, closes = rows[-3:], [float(c["close"]) for c in rows]
    fast = ema(closes, cfg.fast_ema)[-3:]
    touched = any(
        float(c["low"]) <= e if direction == "long" else float(c["high"]) >= e
        for c, e in zip(recent, fast)
    )
    return aligned and touched


class Strategy:
    name = "traderoom-ema-9-15-mtf-v1"

    def __init__(self, config: StrategyConfig | None = None):
        self.config = config or StrategyConfig()

    def on_market_data(self, market_snapshot: dict) -> Signal:
        cfg = self.config
        try:
            h1, m15, m5 = (market_snapshot[k] for k in ("1h", "15m", "5m"))
        except (KeyError, TypeError):
            return Signal(SignalAction.HOLD, "Missing 1h/15m/5m candle series")
        minimum = max(cfg.slow_ema + 2, cfg.atr_period + 1,
                      cfg.volume_lookback + 1, cfg.swing_lookback + 1)
        if not all(_valid(x, minimum) for x in (h1, m15, m5)):
            return Signal(SignalAction.HOLD, "Insufficient or invalid completed OHLCV candles")
        direction = _trend(h1, cfg)
        if not direction:
            return Signal(SignalAction.HOLD, "1H EMA 9/15 trend not aligned and rising/falling")
        momentum_ok, momentum_reason = momentum_regime(m15, cfg)
        if not momentum_ok:
            return Signal(SignalAction.HOLD, momentum_reason)
        if not _pullback(m15, direction, cfg):
            return Signal(SignalAction.HOLD, "15M EMA alignment/pullback not confirmed")
        pattern = candle_pattern(m5)
        expected = "bullish" if direction == "long" else "bearish"
        if not pattern or not pattern.startswith(expected):
            return Signal(SignalAction.HOLD, "No matching 5M pin-bar, engulfing, or strong-body confirmation")
        last = m5[-1]
        o, h, l, cl = (float(last[k]) for k in ("open", "high", "low", "close"))
        prior = m5[-2]
        vol_avg = sum(float(c.get("volume", 0)) for c in m5[-cfg.volume_lookback-1:-1]) / cfg.volume_lookback
        if cfg.require_volume and (vol_avg <= 0 or float(last.get("volume", 0)) < cfg.volume_floor * vol_avg):
            return Signal(SignalAction.HOLD, "5M volume below 80% of prior 20-bar average")
        if direction == "long" and (cl <= float(prior["high"]) or cl < l + .70 * (h-l)):
            return Signal(SignalAction.HOLD, "5M bullish close did not clear prior high / upper 30%")
        if direction == "short" and (cl >= float(prior["low"]) or cl > h - .70 * (h-l)):
            return Signal(SignalAction.HOLD, "5M bearish close did not clear prior low / lower 30%")
        current_atr = atr(m5, cfg.atr_period)
        if current_atr is None:
            return Signal(SignalAction.HOLD, "ATR unavailable")
        trigger = h if direction == "long" else l
        swing = min(float(c["low"]) for c in m5[-cfg.swing_lookback:]) if direction == "long" else max(float(c["high"]) for c in m5[-cfg.swing_lookback:])
        atr_stop = trigger - cfg.atr_stop_multiple * current_atr if direction == "long" else trigger + cfg.atr_stop_multiple * current_atr
        stop = min(swing, atr_stop) if direction == "long" else max(swing, atr_stop)
        risk = trigger - stop if direction == "long" else stop - trigger
        if risk <= 0:
            return Signal(SignalAction.HOLD, "Invalid stop distance")
        target = trigger + cfg.reward_risk*risk if direction == "long" else trigger - cfg.reward_risk*risk
        action = SignalAction.BUY_CE if direction == "long" else SignalAction.BUY_PE
        return Signal(action, f"{direction.upper()} setup: 1H trend + 15M pullback + 5M {pattern}; wait for breakout",
                      entry_trigger=trigger, stop_price=stop, target_price=target,
                      pattern=pattern, max_holding_bars=cfg.max_holding_bars)

    def early_exit_reason(self, position_side: str, latest_5m: Sequence[dict],
                          bars_held: int, entry_price: float, stop_price: float,
                          target_price: float) -> str | None:
        if bars_held >= self.config.max_holding_bars:
            return "time_exit_24_bars"
        if len(latest_5m) < self.config.slow_ema + 2:
            return None
        closes = [float(c["close"]) for c in latest_5m]
        fast = ema(closes, self.config.fast_ema)
        if not fast:
            return None
        if position_side.upper() in ("CE", "LONG") and closes[-1] < fast[-1]:
            return "close_below_ema9"
        if position_side.upper() in ("PE", "SHORT") and closes[-1] > fast[-1]:
            return "close_above_ema9"
        return None
