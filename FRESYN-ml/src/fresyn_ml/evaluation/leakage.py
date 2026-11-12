"""Shared "cut the future" check (Pipeline học máy, mục 4).

Run a computation on the full data and on the data with every row from day D on
deleted; results for days before D must be identical.
"""

from __future__ import annotations

from typing import Callable

import pandas as pd

Compute = Callable[[pd.DataFrame, pd.DataFrame], pd.DataFrame]


def check_cut_future(
    compute: Compute,
    daily: pd.DataFrame,
    hourly: pd.DataFrame,
    cut: pd.Timestamp,
    date_column: str = "date",
) -> int:
    """Raise ``AssertionError`` if ``compute`` changes any result dated before ``cut``.

    ``compute(daily, hourly)`` returns a frame with ``date_column``. Rows dated before
    ``cut`` are compared regardless of row and column order. Returns the number of
    rows compared; zero rows also fails, so the check never passes vacuously.
    """
    cut = pd.Timestamp(cut)
    full = _rows_before(compute(daily, hourly), cut, date_column)
    if full.empty:
        raise AssertionError(f"no result dated before {cut.date()}; the check would prove nothing")
    short = _rows_before(compute(daily[daily["date"] < cut], hourly[hourly["date"] < cut]), cut, date_column)
    try:
        pd.testing.assert_frame_equal(full, short)
    except AssertionError as error:
        raise AssertionError(f"results before {cut.date()} changed when later data was removed: {error}") from None
    return len(full)


def _rows_before(frame: pd.DataFrame, cut: pd.Timestamp, date_column: str) -> pd.DataFrame:
    rows = frame[frame[date_column] < cut].copy()
    # List cells (such as ``warnings``) cannot be sorted; compare them as tuples.
    for column in rows.columns[rows.dtypes == object]:
        rows[column] = rows[column].map(lambda value: tuple(value) if isinstance(value, list) else value)
    columns = sorted(rows.columns)
    return rows[columns].sort_values(columns, ignore_index=True)
