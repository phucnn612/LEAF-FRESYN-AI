"""Point-forecast baselines (docs/04-Thuc-nghiem/Phuong-phap-co-so.md)."""

from __future__ import annotations

import pandas as pd


def moving_average(daily: pd.DataFrame, window: int = 7) -> pd.DataFrame:
    """Mean of observed sales on days ``T-window .. T-1`` for every product and day ``T``.

    Returns ``product_code, date, point`` for each calendar day from a product's
    first day to the day after its last, so ``p(T)`` exists for the next target day.
    ``point`` is NaN when any day of the window has no row. Uses only days before T.
    """
    parts = []
    for product, rows in daily.groupby("product_code", sort=True):
        sales = rows.set_index("date")["sale_qty"].sort_index()
        days = pd.date_range(sales.index.min(), sales.index.max() + pd.Timedelta(days=1), freq="D")
        sales = sales.reindex(days)
        point = sales.rolling(window, min_periods=window).mean().shift(1)
        parts.append(pd.DataFrame({"product_code": product, "date": days, "point": point.to_numpy()}))
    if not parts:
        return pd.DataFrame(
            {
                "product_code": daily["product_code"].iloc[:0],
                "date": pd.Series(dtype="datetime64[ns]"),
                "point": pd.Series(dtype="float64"),
            }
        )
    return pd.concat(parts, ignore_index=True)


def seasonal_naive(daily: pd.DataFrame, lag: int = 7) -> pd.DataFrame:
    """Observed sales of day ``T-lag`` for every product and day ``T`` (same weekday last week).

    Same output and calendar as ``moving_average``; ``point`` is NaN when day ``T-lag`` has no row.
    """
    parts = []
    for product, rows in daily.groupby("product_code", sort=True):
        sales = rows.set_index("date")["sale_qty"].sort_index()
        days = pd.date_range(sales.index.min(), sales.index.max() + pd.Timedelta(days=1), freq="D")
        parts.append(pd.DataFrame({"product_code": product, "date": days, "point": sales.reindex(days).shift(lag).to_numpy()}))
    if not parts:
        return moving_average(daily)
    return pd.concat(parts, ignore_index=True)
