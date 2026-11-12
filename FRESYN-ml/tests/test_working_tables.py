from pathlib import Path

import pandas as pd
import pytest
from synthetic import make_csv_frame

from fresyn_ml.data import load_selling_hours, to_working_tables, validate_csv

FIXTURE = Path(__file__).parent / "fixtures" / "freshretailnet_train_sample.csv"


def sample() -> pd.DataFrame:
    return pd.read_csv(FIXTURE, dtype=str, keep_default_na=False)


def test_selling_hours_come_from_config():
    assert load_selling_hours() == (6, 21)


def test_sample_converts_to_two_tables():
    frame = sample()
    daily, hourly = to_working_tables(frame)
    assert len(daily) == 180
    assert len(hourly) == 180 * 24
    assert pd.api.types.is_datetime64_any_dtype(daily["date"])
    assert daily["sale_qty"].dtype == "float64"
    assert hourly["hour"].min() == 0 and hourly["hour"].max() == 23
    assert str(hourly["is_stockout"].dtype) == "boolean"


def test_hourly_sums_match_daily():
    daily, hourly = to_working_tables(sample())
    totals = hourly.groupby(["product_code", "date"])["sale_qty"].sum()
    merged = daily.set_index(["product_code", "date"])["sale_qty"].to_frame().join(totals.rename("hourly_total"))
    assert (merged["sale_qty"] - merged["hourly_total"]).abs().max() < 1e-6


def test_stockout_values_follow_source_cells():
    frame = sample()
    _, hourly = to_working_tables(frame)
    first = frame.iloc[0]
    rows = hourly[(hourly["product_code"] == first["product_code"]) & (hourly["date"] == first["date"])]
    expected = [bool(int(first[f"hour_stockout_{h:02d}"])) for h in range(24)]
    assert rows.sort_values("hour")["is_stockout"].tolist() == expected


def test_empty_flag_cells_stay_unknown():
    frame = make_csv_frame()
    _, hourly = to_working_tables(frame)
    blind = hourly[hourly["product_code"] == "BLIND"]
    third_day = blind[blind["date"] == pd.Timestamp("2026-01-03")]
    assert third_day["is_stockout"].isna().all()
    # Outside the selling window the generator also leaves flags empty.
    full = hourly[(hourly["product_code"] == "FULL") & (hourly["date"] == pd.Timestamp("2026-01-01"))]
    assert full.loc[full["hour"] == 3, "is_stockout"].isna().all()
    assert (full.loc[full["in_selling_hours"], "is_stockout"] == False).all()  # noqa: E712
    assert not full["is_stockout"].isna().all()


def test_in_selling_hours_marks_06_to_21():
    _, hourly = to_working_tables(make_csv_frame(days=2))
    inside = sorted(hourly.loc[hourly["in_selling_hours"], "hour"].unique())
    assert inside == list(range(6, 22))


def test_daily_only_file_gives_empty_hourly():
    frame = make_csv_frame(with_hourly=False)
    assert validate_csv(frame)["total_errors"] == 0
    daily, hourly = to_working_tables(frame)
    assert len(daily) == 90
    assert hourly.empty
    assert list(hourly.columns) == ["product_code", "date", "hour", "sale_qty", "is_stockout", "in_selling_hours"]


def test_flags_only_file_has_no_hourly_sales():
    frame = make_csv_frame(days=3)
    frame = frame.drop(columns=[c for c in frame.columns if c.startswith("hour_sale_")])
    _, hourly = to_working_tables(frame)
    assert len(hourly) == 9 * 24
    assert hourly["sale_qty"].isna().all()
    assert hourly["is_stockout"].notna().any()


def test_sales_only_file_has_unknown_flags():
    frame = make_csv_frame(days=3)
    frame = frame.drop(columns=[c for c in frame.columns if c.startswith("hour_stockout_")])
    _, hourly = to_working_tables(frame)
    assert hourly["is_stockout"].isna().all()
    assert hourly["sale_qty"].notna().all()


def test_synthetic_table_totals_and_stockouts():
    frame = make_csv_frame()
    assert validate_csv(frame)["total_errors"] == 0
    daily, hourly = to_working_tables(frame)
    totals = hourly.groupby(["product_code", "date"])["sale_qty"].sum().reset_index()
    merged = daily.merge(totals, on=["product_code", "date"], suffixes=("", "_h"))
    assert (merged["sale_qty"] - merged["sale_qty_h"]).abs().max() < 1e-6
    out = hourly[hourly["product_code"] == "OUT"].groupby("date")["is_stockout"].any()
    assert int(out.sum()) == 6  # days 5, 10, ... 30 of 30


def test_invalid_table_is_rejected():
    frame = sample()
    frame.loc[0, "sale_qty"] = "abc"
    with pytest.raises(ValueError, match="validation failed"):
        to_working_tables(frame)
