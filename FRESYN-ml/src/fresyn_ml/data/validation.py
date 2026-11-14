"""Version 0.1 semantic CSV checks on an already decoded table.

File size, encoding and CSV parsing belong to the backend. No database or HTTP here.
"""

from __future__ import annotations

from decimal import Decimal, localcontext

import numpy as np
import pandas as pd

REQUIRED = ("product_code", "date", "sale_qty", "quantity_unit")
OPTIONAL = ("product_name",)
HOUR_SALE = tuple(f"hour_sale_{hour:02d}" for hour in range(24))
HOUR_STOCKOUT = tuple(f"hour_stockout_{hour:02d}" for hour in range(24))
ALLOWED = set(REQUIRED + OPTIONAL + HOUR_SALE + HOUR_STOCKOUT)
DATE_PATTERN = r"[0-9]{4}-[0-9]{2}-[0-9]{2}"
QUANTITY_PATTERN = r"[0-9]+(?:\.[0-9]+)?"
SUM_TOLERANCE = Decimal("0.000001")
MAX_ERROR_DETAILS = 100
MAX_PRODUCT_CODE_BYTES = 1024
# Days counted back from the latest valid date, inclusive. Bounds the per-product
# calendar that module B builds (otherwise two rows 200 years apart become 73,000).
MAX_DATE_SPAN_DAYS = 730


def validate_csv(frame: pd.DataFrame) -> dict[str, object]:
    """Return ``{"total_errors": n, "details": [...]}`` for CSV 0.1.

    ``details`` holds at most ``MAX_ERROR_DETAILS`` ``{row, column, code}`` errors,
    ordered by row then by check; row 1 is the CSV header. The caller must parse
    with strings and preserve empty cells, for example
    ``pd.read_csv(path, dtype=str, keep_default_na=False)``.
    """
    header: list[dict[str, object]] = []

    def add(column: str, code: str) -> None:
        header.append({"row": 1, "column": column, "code": code})

    columns = set(frame.columns)
    for column in REQUIRED:
        if column not in columns:
            add(column, "missing_column")
    for column in frame.columns:
        if column not in ALLOWED:
            add(str(column), "unsupported_column")
    for group in (HOUR_SALE, HOUR_STOCKOUT):
        present = columns.intersection(group)
        if present and len(present) != 24:
            for column in group:
                if column not in present:
                    add(column, "missing_hour_column")
    if frame.empty:
        add("", "empty_table")
    if frame.empty or any(column not in columns for column in REQUIRED):
        return {"total_errors": len(header), "details": header[:MAX_ERROR_DETAILS]}

    # Each check is (column, code, boolean mask over rows); list order is the
    # tie-break between errors on the same row.
    checks = _row_checks(frame.reset_index(drop=True), columns)
    total = len(header) + sum(int(mask.sum()) for _, _, mask in checks)
    remaining = MAX_ERROR_DETAILS - len(header)
    details = list(header[:MAX_ERROR_DETAILS])
    if remaining > 0:
        # Only the first `remaining` hits of each check can reach the output.
        rows, order = [], []
        for index, (_, _, mask) in enumerate(checks):
            hits = np.flatnonzero(mask)[:remaining]
            rows.append(hits)
            order.append(np.full(len(hits), index))
        rows_all, order_all = np.concatenate(rows), np.concatenate(order)
        for position in np.lexsort((order_all, rows_all))[:remaining]:
            column, code, _ = checks[order_all[position]]
            details.append({"row": int(rows_all[position]) + 2, "column": column, "code": code})
    return {"total_errors": total, "details": details}


def _text(frame: pd.DataFrame, column: str) -> pd.Series:
    return frame[column].astype(str).str.strip()


def _row_checks(frame: pd.DataFrame, columns: set[str]) -> list[tuple[str, str, np.ndarray]]:
    code = _text(frame, "product_code")
    unit = _text(frame, "quantity_unit")
    date_text = _text(frame, "date")

    has_code = code.ne("")
    has_unit = unit.ne("")
    known = has_code & has_unit
    first_unit = unit.where(known).groupby(code.where(known)).transform("first")
    inconsistent = known & unit.ne(first_unit)

    date_shape = date_text.str.fullmatch(DATE_PATTERN)
    parsed = pd.to_datetime(date_text.where(date_shape), format="%Y-%m-%d", errors="coerce")
    invalid_date = ~date_shape | parsed.isna()
    # Whole days, so the window never under- or overflows a nanosecond Timestamp.
    days = parsed.to_numpy(dtype="datetime64[D]")
    known_day = ~np.isnat(days)
    too_old = pd.Series(False, index=frame.index)
    if known_day.any():
        oldest_allowed = days[known_day].max() - np.timedelta64(MAX_DATE_SPAN_DAYS - 1, "D")
        too_old[:] = known_day & (days < oldest_allowed)
    keyed = has_code & date_shape
    duplicate = keyed & pd.DataFrame({"c": code, "d": date_text}).where(keyed).duplicated()

    def is_quantity(column: str) -> pd.Series:
        return _text(frame, column).str.fullmatch(QUANTITY_PATTERN)

    daily_ok = is_quantity("sale_qty")
    checks: list[tuple[str, str, pd.Series]] = [
        ("product_code", "required", ~has_code),
        ("product_code", "product_code_too_long", code.str.encode("utf-8").str.len() > MAX_PRODUCT_CODE_BYTES),
        ("quantity_unit", "required", ~has_unit),
        ("quantity_unit", "inconsistent_unit", inconsistent),
        ("date", "invalid_date", invalid_date),
        ("date", "date_out_of_range", too_old),
        ("date", "duplicate_product_date", duplicate),
        ("sale_qty", "invalid_quantity", ~daily_ok),
    ]
    if set(HOUR_SALE).issubset(columns):
        hourly_ok = {column: is_quantity(column) for column in HOUR_SALE}
        checks += [(column, "invalid_quantity", ~ok) for column, ok in hourly_ok.items()]
        comparable = daily_ok & pd.concat(hourly_ok, axis=1).all(axis=1)
        checks.append(("sale_qty", "hourly_sum_mismatch", _sum_mismatch(frame, comparable)))
    if set(HOUR_STOCKOUT).issubset(columns):
        for column in HOUR_STOCKOUT:
            checks.append((column, "invalid_stockout", ~_text(frame, column).isin(("", "0", "1"))))
    return [(column, error, mask.to_numpy(dtype=bool)) for column, error, mask in checks]


def _sum_mismatch(frame: pd.DataFrame, comparable: pd.Series) -> pd.Series:
    """Compare 24 hourly values with the daily value using exact decimals.

    Floats decide every row far from the tolerance; rows near it, or beyond float
    range, are recomputed with ``Decimal`` so the contract stays exact.
    """
    result = pd.Series(False, index=frame.index)
    rows = frame.loc[comparable.to_numpy(dtype=bool)]
    if rows.empty:
        return result
    daily = rows["sale_qty"].astype(float).to_numpy()
    hourly = rows[list(HOUR_SALE)].astype(float).to_numpy()
    with np.errstate(invalid="ignore", over="ignore"):
        gap = np.abs(hourly.sum(axis=1) - daily)
        scale = np.abs(hourly).sum(axis=1) + np.abs(daily)
        band = 1e-12 * scale + 1e-12
        tolerance = float(SUM_TOLERANCE)
        unsure = ~np.isfinite(gap) | ~np.isfinite(band) | (np.abs(gap - tolerance) <= band)
    mismatch = gap > tolerance
    for position in np.flatnonzero(unsure):
        row = rows.iloc[position]
        quantities = [Decimal(str(row[column]).strip()) for column in HOUR_SALE]
        daily_value = Decimal(str(row["sale_qty"]).strip())
        values = quantities + [daily_value]
        integer_width = max(1, max(value.adjusted() + 1 for value in values))
        fractional_width = max(0, max(-value.as_tuple().exponent for value in values))
        with localcontext() as context:
            # Two carry digits cover a sum of 24 nonnegative source values.
            context.prec = max(28, integer_width + fractional_width + 2)
            total = sum(quantities)
            mismatch[position] = abs(total - daily_value) > SUM_TOLERANCE
    result.loc[rows.index] = mismatch
    return result
