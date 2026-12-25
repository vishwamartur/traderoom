"""Strict CSV ingestion for historical index and option candles.

Expected timestamps are candle-open times. Naive timestamps are interpreted in
Asia/Kolkata by default; aware timestamps are converted to that timezone.
No vendor-specific API or credentials are required.
"""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


class DataValidationError(ValueError):
    """Raised when a historical dataset cannot be trusted for simulation."""


_REQUIRED_OHLCV = ("timestamp", "open", "high", "low", "close", "volume")


def _timestamp(value: str, timezone: ZoneInfo) -> datetime:
    raw = value.strip()
    if not raw:
        raise DataValidationError("empty timestamp")
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError as exc:
        raise DataValidationError(f"invalid timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone)
    return parsed.astimezone(timezone)


def load_candles(
    path: str | Path,
    *,
    interval_minutes: int,
    timezone: str = "Asia/Kolkata",
) -> list[dict[str, Any]]:
    """Load normalized OHLCV CSV; preserve row order and reject bad chronology.

    Required headers: timestamp,open,high,low,close,volume.
    Timestamps represent candle opens. Interval alignment and exchange sessions
    are intentionally not guessed because data vendors use different bar labels.
    """
    if interval_minutes <= 0:
        raise ValueError("interval_minutes must be positive")
    try:
        tz = ZoneInfo(timezone)
    except ZoneInfoNotFoundError as exc:
        raise ValueError(f"unknown timezone: {timezone}") from exc

    rows: list[dict[str, Any]] = []
    previous: datetime | None = None
    source = Path(path)
    try:
        handle = source.open("r", newline="", encoding="utf-8-sig")
    except OSError as exc:
        raise DataValidationError(f"cannot read {source}: {exc}") from exc

    with handle:
        reader = csv.DictReader(handle)
        headers = {h.strip().lower() for h in (reader.fieldnames or [])}
        missing = sorted(set(_REQUIRED_OHLCV) - headers)
        if missing:
            raise DataValidationError(f"missing required columns: {', '.join(missing)}")

        for line, raw in enumerate(reader, start=2):
            row = {str(k).strip().lower(): (v.strip() if isinstance(v, str) else v)
                   for k, v in raw.items() if k is not None}
            try:
                ts = _timestamp(str(row["timestamp"]), tz)
                values = {key: float(row[key]) for key in ("open", "high", "low", "close", "volume")}
            except (KeyError, TypeError, ValueError) as exc:
                raise DataValidationError(f"line {line}: missing or non-numeric OHLCV value") from exc
            if not all(value == value and abs(value) != float("inf") for value in values.values()):
                raise DataValidationError(f"line {line}: OHLCV values must be finite")
            o, h, low, close, volume = (values[k] for k in ("open", "high", "low", "close", "volume"))
            if low <= 0 or volume < 0 or h < max(o, close) or low > min(o, close) or h < low:
                raise DataValidationError(f"line {line}: invalid OHLCV relationship")
            if previous is not None:
                delta = (ts - previous).total_seconds()
                if delta <= 0:
                    reason = "duplicate" if delta == 0 else "out-of-order"
                    raise DataValidationError(f"line {line}: {reason} timestamp")
                if delta % (interval_minutes * 60) != 0:
                    raise DataValidationError(
                        f"line {line}: timestamp gap is not a multiple of {interval_minutes} minutes"
                    )
            previous = ts
            item: dict[str, Any] = {"timestamp": ts.isoformat(), **values}
            for optional in ("symbol", "expiry", "option_type", "underlying"):
                if row.get(optional):
                    item[optional] = row[optional]
            for optional in ("strike", "bid", "ask", "open_interest"):
                if row.get(optional):
                    try:
                        item[optional] = float(row[optional])
                    except ValueError as exc:
                        raise DataValidationError(f"line {line}: invalid {optional}") from exc
            rows.append(item)

    if not rows:
        raise DataValidationError("dataset contains no candle rows")
    return rows


def load_option_candles(
    path: str | Path,
    *,
    interval_minutes: int,
    timezone: str = "Asia/Kolkata",
) -> list[dict[str, Any]]:
    """Load option candles and require contract identity plus quote fields."""
    rows = load_candles(path, interval_minutes=interval_minutes, timezone=timezone)
    required = ("symbol", "expiry", "strike", "option_type", "bid", "ask")
    for index, row in enumerate(rows, start=2):
        missing = [key for key in required if key not in row]
        if missing:
            raise DataValidationError(
                f"line {index}: option data missing {', '.join(missing)}"
            )
        if row["strike"] <= 0 or row["bid"] < 0 or row["ask"] < row["bid"]:
            raise DataValidationError(f"line {index}: invalid option strike or bid/ask")
        if row["option_type"].upper() not in ("CE", "PE"):
            raise DataValidationError(f"line {index}: option_type must be CE or PE")
        row["option_type"] = row["option_type"].upper()
    return rows
