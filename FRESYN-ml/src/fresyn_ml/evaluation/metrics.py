"""Error metrics and the "in stock all selling hours" mask.

Conventions (fixed here so every method is compared the same way):

* ``error = forecast - actual``, so a positive bias means over-forecasting.
* ``wape`` and ``bias`` are relative to ``sum(actual)``. When that sum is 0 they
  return ``nan`` (undefined), never 0 or inf, so callers cannot mistake it for a
  perfect score. ``mae`` is in the sales unit and is ``nan`` only for empty input.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from fresyn_ml.data.working import load_selling_hours


def _pair(actual, forecast) -> tuple[np.ndarray, np.ndarray]:
    a = np.asarray(actual, dtype=float)
    f = np.asarray(forecast, dtype=float)
    if a.shape != f.shape:
        raise ValueError(f"actual and forecast must have the same shape, got {a.shape} and {f.shape}")
    if np.isnan(a).any() or np.isnan(f).any():
        raise ValueError("actual and forecast must not contain NaN; drop excluded days first")
    return a, f


def mae(actual, forecast) -> float:
    """Mean absolute error."""
    a, f = _pair(actual, forecast)
    return float(np.abs(f - a).mean()) if a.size else float("nan")


def wape(actual, forecast) -> float:
    """Weighted absolute percentage error: ``sum|f - a| / sum(a)`` (``nan`` if sum(a) is 0)."""
    a, f = _pair(actual, forecast)
    total = a.sum()
    return float(np.abs(f - a).sum() / total) if total > 0 else float("nan")


def bias(actual, forecast) -> float:
    """Relative bias: ``sum(f - a) / sum(a)``. Positive means over-forecast (``nan`` if sum(a) is 0)."""
    a, f = _pair(actual, forecast)
    total = a.sum()
    return float((f - a).sum() / total) if total > 0 else float("nan")


IN_STOCK, STOCKOUT, UNKNOWN = "in_stock", "stockout", "unknown"


def stock_status(
    daily: pd.DataFrame, hourly: pd.DataFrame, selling_hours: tuple[int, int] | None = None
) -> pd.Series:
    """Per ``daily`` row: ``stockout`` if any selling hour is flagged out, ``in_stock`` if
    every selling hour is known in stock, otherwise ``unknown`` (unknown or missing
    flags, or no ``hourly`` table)."""
    start, end = selling_hours or load_selling_hours()
    window = hourly[hourly["hour"].between(start, end)]
    keys = [window["product_code"], window["date"]]
    flags = window["is_stockout"]
    out = flags.eq(True).fillna(False).groupby(keys).any()
    # Count distinct hours, so a duplicated hour cannot stand in for a missing one.
    clear_hours = window["hour"].where(flags.eq(False).fillna(False))
    clear = clear_hours.groupby(keys).nunique().eq(end - start + 1)
    index = pd.MultiIndex.from_frame(daily[["product_code", "date"]])
    status = pd.Series(UNKNOWN, index=daily.index, name="stock_status")
    status[index.isin(clear[clear].index)] = IN_STOCK
    status[index.isin(out[out].index)] = STOCKOUT
    return status


def in_stock_mask(
    daily: pd.DataFrame, hourly: pd.DataFrame, selling_hours: tuple[int, int] | None = None
) -> pd.Series:
    """Boolean Series aligned to ``daily``: True when the day was in stock all selling hours.

    A day counts only if every hour of the window has a known ``is_stockout == False``.
    Any stocked-out hour, any unknown flag or any missing hour makes it False, because
    only then is observed sales equal to true demand. A file without ``hourly``
    gives all False.
    """
    return stock_status(daily, hourly, selling_hours).eq(IN_STOCK).rename("in_stock")
