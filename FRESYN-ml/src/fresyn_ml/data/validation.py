"""Proposed version 0.1 semantic CSV checks on an already decoded table.

File size, encoding and CSV parsing belong to the backend. No database or HTTP here.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
import re

import pandas as pd

REQUIRED = ("product_code", "date", "sale_qty", "quantity_unit")
OPTIONAL = ("product_name",)
HOUR_SALE = tuple(f"hour_sale_{hour:02d}" for hour in range(24))
HOUR_STOCKOUT = tuple(f"hour_stockout_{hour:02d}" for hour in range(24))
ALLOWED = set(REQUIRED + OPTIONAL + HOUR_SALE + HOUR_STOCKOUT)
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")


def validate_csv(frame: pd.DataFrame) -> list[dict[str, object]]:
    """Return stable ``{row, column, code}`` errors; row 1 is the CSV header.

    The caller must parse with strings and preserve empty cells, for example
    ``pd.read_csv(path, dtype=str, keep_default_na=False)``.
    """
    errors: list[dict[str, object]] = []

    def add(row: int, column: str, code: str) -> None:
        errors.append({"row": row, "column": column, "code": code})

    columns = set(frame.columns)
    for column in REQUIRED:
        if column not in columns:
            add(1, column, "missing_column")
    for column in frame.columns:
        if column not in ALLOWED:
            add(1, str(column), "unsupported_column")
    for group in (HOUR_SALE, HOUR_STOCKOUT):
        present = columns.intersection(group)
        if present and len(present) != 24:
            for column in group:
                if column not in present:
                    add(1, column, "missing_hour_column")
    if frame.empty:
        add(1, "", "empty_table")
    if any(column not in columns for column in REQUIRED):
        return errors

    seen: set[tuple[str, str]] = set()
    units: dict[str, str] = {}
    has_sales = set(HOUR_SALE).issubset(columns)
    has_stockout = set(HOUR_STOCKOUT).issubset(columns)
    for row_number, (_, row) in enumerate(frame.iterrows(), start=2):
        code = str(row["product_code"]).strip()
        date_text = str(row["date"]).strip()
        unit = str(row["quantity_unit"]).strip()
        if not code:
            add(row_number, "product_code", "required")
        if not unit:
            add(row_number, "quantity_unit", "required")
        elif code and code in units and units[code] != unit:
            add(row_number, "quantity_unit", "inconsistent_unit")
        elif code:
            units[code] = unit
        if not DATE_RE.fullmatch(date_text):
            add(row_number, "date", "invalid_date")
        else:
            try:
                date.fromisoformat(date_text)
            except ValueError:
                add(row_number, "date", "invalid_date")
        if code and DATE_RE.fullmatch(date_text):
            key = (code, date_text)
            if key in seen:
                add(row_number, "date", "duplicate_product_date")
            seen.add(key)

        def quantity(column: str) -> Decimal | None:
            value = str(row[column]).strip()
            try:
                number = Decimal(value)
            except InvalidOperation:
                add(row_number, column, "invalid_quantity")
                return None
            if not number.is_finite() or number < 0:
                add(row_number, column, "invalid_quantity")
                return None
            return number

        daily = quantity("sale_qty")
        if has_sales:
            hourly = [quantity(column) for column in HOUR_SALE]
            if daily is not None and all(value is not None for value in hourly):
                if abs(sum(hourly) - daily) > Decimal("0.000001"):
                    add(row_number, "sale_qty", "hourly_sum_mismatch")
        if has_stockout:
            for column in HOUR_STOCKOUT:
                value = str(row[column]).strip()
                if value not in ("", "0", "1"):
                    add(row_number, column, "invalid_stockout")
    return errors
