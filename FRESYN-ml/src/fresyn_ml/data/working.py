"""Turn a validated CSV 0.1 table into the ``daily`` and ``hourly`` working tables.

Columns and missing-value rules follow the "Bảng làm việc và trạng thái thiếu"
section of docs/03-Ky-thuat/Data-Contract-Backend-ML.md.
"""

from __future__ import annotations

from pathlib import Path
import sys

import pandas as pd
import yaml

from .validation import HOUR_SALE, HOUR_STOCKOUT, validate_csv

_source_config = Path(__file__).resolve().parents[3] / "configs" / "data.yaml"
DATA_CONFIG = _source_config if _source_config.is_file() else Path(sys.prefix) / "share" / "fresyn-ml" / "configs" / "data.yaml"
DAILY_COLUMNS = ["product_code", "date", "sale_qty", "quantity_unit"]
HOURLY_COLUMNS = ["product_code", "date", "hour", "sale_qty", "is_stockout", "in_selling_hours"]


def load_selling_hours(path: Path = DATA_CONFIG) -> tuple[int, int]:
    """Return the inclusive ``(start, end)`` selling hours from ``data.yaml``."""
    hours = yaml.safe_load(path.read_text(encoding="utf-8"))["selling_hours"]
    start, end = int(hours["start"]), int(hours["end"])
    if not 0 <= start <= end <= 23:
        raise ValueError(f"selling_hours must satisfy 0 <= start <= end <= 23, got {start}..{end}")
    return start, end


def to_working_tables(
    frame: pd.DataFrame, selling_hours: tuple[int, int] | None = None
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return ``(daily, hourly)`` for a CSV 0.1 table that passes ``validate_csv``.

    ``frame`` is read as strings (``dtype=str, keep_default_na=False``).
    ``daily`` has one row per product and date. ``hourly`` has one row per product,
    date and hour, with ``sale_qty`` NaN when the file has no hourly sales and
    ``is_stockout`` ``<NA>`` (unknown) for an empty or absent flag. It is empty when
    the file has neither hourly group. ``in_selling_hours`` marks the configured window.
    """
    report = validate_csv(frame)
    if report["total_errors"]:
        raise ValueError(f"CSV 0.1 validation failed with {report['total_errors']} error(s)")
    start, end = selling_hours or load_selling_hours()

    keys = pd.DataFrame(
        {
            "product_code": frame["product_code"].str.strip(),
            "date": pd.to_datetime(frame["date"].str.strip(), format="%Y-%m-%d"),
        }
    )
    daily = keys.assign(
        sale_qty=frame["sale_qty"].str.strip().astype(float),
        quantity_unit=frame["quantity_unit"].str.strip(),
    )[DAILY_COLUMNS].reset_index(drop=True)

    parts = []
    if set(HOUR_SALE).issubset(frame.columns):
        parts.append(_long(frame, HOUR_SALE, "sale_qty", lambda s: s.str.strip().astype(float)))
    if set(HOUR_STOCKOUT).issubset(frame.columns):
        parts.append(_long(frame, HOUR_STOCKOUT, "is_stockout", _flag))
    if not parts:
        return daily, _empty_hourly()

    hourly = pd.concat([part.set_index(["row", "hour"]) for part in parts], axis=1).reset_index()
    hourly = hourly.join(keys, on="row").sort_values(["row", "hour"], ignore_index=True)
    if "sale_qty" not in hourly:
        hourly["sale_qty"] = float("nan")
    if "is_stockout" not in hourly:
        hourly["is_stockout"] = pd.Series(pd.NA, index=hourly.index, dtype="boolean")
    hourly["in_selling_hours"] = hourly["hour"].between(start, end)
    return daily, hourly[HOURLY_COLUMNS]


def _long(frame: pd.DataFrame, columns: tuple[str, ...], name: str, convert) -> pd.DataFrame:
    """Melt 24 hour columns into ``row, hour, <name>`` rows."""
    values = pd.DataFrame({hour: convert(frame[column]) for hour, column in enumerate(columns)})
    long = values.rename_axis("row").reset_index().melt(id_vars="row", var_name="hour", value_name=name)
    long["hour"] = long["hour"].astype("int64")
    return long


def _flag(column: pd.Series) -> pd.Series:
    text = column.str.strip()
    return text.map({"0": False, "1": True}).astype("boolean")


def _empty_hourly() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "product_code": pd.Series(dtype="object"),
            "date": pd.Series(dtype="datetime64[ns]"),
            "hour": pd.Series(dtype="int64"),
            "sale_qty": pd.Series(dtype="float64"),
            "is_stockout": pd.Series(dtype="boolean"),
            "in_selling_hours": pd.Series(dtype="bool"),
        }
    )[HOURLY_COLUMNS]
