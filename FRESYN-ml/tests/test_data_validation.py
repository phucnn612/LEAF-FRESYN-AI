import time
from decimal import localcontext
from pathlib import Path

import pandas as pd
import pytest

from fresyn_ml.data import MAX_ERROR_DETAILS, validate_csv

FIXTURE = Path(__file__).parent / "fixtures" / "freshretailnet_train_sample.csv"


def table() -> pd.DataFrame:
    return pd.read_csv(FIXTURE, dtype=str, keep_default_na=False)


def found(frame: pd.DataFrame) -> set[tuple[str, int, str]]:
    return {(error["code"], error["row"], error["column"]) for error in validate_csv(frame)["details"]}


def codes(frame: pd.DataFrame) -> set[str]:
    return {code for code, _, _ in found(frame)}


def test_official_source_fixture_is_valid():
    frame = table()
    assert len(frame) == 180
    assert validate_csv(frame) == {"total_errors": 0, "details": []}


@pytest.mark.parametrize("product_code, too_long", [
    ("a" * 1024, False), ("a" * 1025, True),
    ("ắ" * 341 + "a", False), ("ắ" * 342, True),
    ("🍎" * 256, False), ("🍎" * 257, True),
    (" \t" + "a" * 1024 + " \n", False),
])
def test_product_code_limit_counts_utf8_bytes_after_trim(product_code, too_long):
    frame = table().iloc[:1].copy()
    frame.loc[0, "product_code"] = product_code
    expected = {("product_code_too_long", 2, "product_code")} if too_long else set()
    assert found(frame) == expected


def test_long_code_errors_are_bounded_and_do_not_echo_input():
    frame = table().iloc[:120].copy()
    frame["product_code"] = "PRIVATE_MARKER" + "a" * 1024
    frame["date"] = pd.date_range("2026-01-01", periods=120).strftime("%Y-%m-%d")
    result = validate_csv(frame)
    assert result["total_errors"] == 120
    assert result["details"] == [
        {"row": row, "column": "product_code", "code": "product_code_too_long"}
        for row in range(2, 102)
    ]
    assert "PRIVATE_MARKER" not in str(result)


def test_rejects_invalid_row_and_preserves_location():
    frame = table()
    frame.loc[0, "sale_qty"] = "-1"
    frame.loc[0, "hour_stockout_06"] = "unknown"
    frame.loc[1, "date"] = frame.loc[0, "date"]
    frame.loc[2, "hour_sale_12"] = "99"
    assert {("invalid_quantity", 2, "sale_qty"),
            ("invalid_stockout", 2, "hour_stockout_06"),
            ("duplicate_product_date", 3, "date"),
            ("hourly_sum_mismatch", 4, "sale_qty")} <= found(frame)


def test_daily_only_and_unknown_stock_signal_are_allowed():
    frame = table().loc[:0, ["product_code", "date", "sale_qty", "quantity_unit"]]
    assert validate_csv(frame)["total_errors"] == 0
    frame["hour_stockout_00"] = ""
    assert "missing_hour_column" in codes(frame)


def test_missing_required_and_bad_calendar_date():
    frame = table().loc[:0].copy()
    frame.loc[0, "date"] = "2024-02-30"
    assert codes(frame) == {"invalid_date"}
    assert "missing_column" in codes(frame.drop(columns="quantity_unit"))


def test_rejects_rows_older_than_the_date_window():
    frame = table().iloc[:3].copy()
    frame["product_code"] = ["A", "A", "B"]
    frame["date"] = ["2022-07-02", "2022-07-01", "2024-06-30"]  # day 730 and 731, counting 2024-06-30 as day 1
    assert found(frame) == {("date_out_of_range", 3, "date")}
    frame.loc[2, "date"] = "2024-02-30"  # invalid dates do not set the window
    assert codes(frame) == {"invalid_date"}


@pytest.mark.parametrize("dates, expected", [
    (["1677-09-22"], set()),  # near the nanosecond Timestamp floor of pandas 2
    (["1677-09-22", "2262-04-10"], {("date_out_of_range", 2, "date")}),
])
def test_date_window_does_not_overflow_at_timestamp_bounds(dates, expected):
    frame = table().iloc[:len(dates)].copy()
    frame["product_code"] = [f"P{i}" for i in range(len(dates))]
    frame["date"] = dates
    assert found(frame) == expected


def test_source_mapping_preserves_hourly_stock_signal():
    from fresyn_ml.data import freshretailnet_to_csv

    source = pd.DataFrame({
        "store_id": [18], "product_id": [366], "dt": ["2024-03-28"],
        "sale_amount": [2.0], "hours_sale": [[1.0, 1.0] + [0.0] * 22],
        "hours_stock_status": [[0] * 6 + [1] + [0] * 17],
    })
    mapped = freshretailnet_to_csv(source)
    assert mapped.loc[0, "product_code"] == "frn:18:366"
    assert mapped.loc[0, "quantity_unit"] == "normalized"
    assert mapped.loc[0, "hour_stockout_06"] == 1
    assert validate_csv(mapped.astype(str))["total_errors"] == 0


def test_rejects_changed_unit_and_unrecognized_column():
    frame = table().loc[:1].copy()
    frame.loc[1, "quantity_unit"] = "kg"
    frame["ignored_price"] = "10"
    assert codes(frame) == {"inconsistent_unit", "unsupported_column"}


@pytest.mark.parametrize("value", ["1_000", "1e3", "+2", "2,5", "-0", ".5", "5.", "1 000", "NaN", "inf", "٣"])
def test_rejects_quantity_outside_ascii_decimal_form(value):
    frame = table().loc[:0, ["product_code", "date", "sale_qty", "quantity_unit"]].copy()
    frame.loc[0, "sale_qty"] = value
    assert found(frame) == {("invalid_quantity", 2, "sale_qty")}


@pytest.mark.parametrize("value", ["0", "2", "2.5", "007.250", " 3 "])
def test_accepts_ascii_decimal_quantity(value):
    frame = table().loc[:0, ["product_code", "date", "sale_qty", "quantity_unit"]].copy()
    frame.loc[0, "sale_qty"] = value
    assert validate_csv(frame)["total_errors"] == 0


def test_hourly_sum_uses_exact_decimal_tolerance():
    frame = table().loc[:0, ["product_code", "date", "sale_qty", "quantity_unit"]].copy()
    for hour in range(24):
        frame[f"hour_sale_{hour:02d}"] = "0"
    frame.loc[0, "hour_sale_10"] = "0.1"
    frame.loc[0, "hour_sale_11"] = "0.2"
    frame.loc[0, "sale_qty"] = "0.300001"
    assert validate_csv(frame)["total_errors"] == 0
    frame.loc[0, "sale_qty"] = "0.3000011"
    assert codes(frame) == {"hourly_sum_mismatch"}


@pytest.mark.parametrize("daily, expected_errors", [
    ("2.400001000000000000000000000024", 0),
    ("2.400001000000000000000000000025", 1),
])
def test_hourly_sum_keeps_source_precision_and_preserves_caller_context(daily, expected_errors):
    frame = table().loc[:0, ["product_code", "date", "sale_qty", "quantity_unit"]].copy()
    frame.loc[0, "sale_qty"] = daily
    for hour in range(24):
        frame[f"hour_sale_{hour:02d}"] = "0.100000000000000000000000000001"
    with localcontext() as context:
        context.prec = 7
        result = validate_csv(frame)
        assert context.prec == 7
    assert result["total_errors"] == expected_errors
    if expected_errors:
        assert result["details"] == [{"row": 2, "column": "sale_qty", "code": "hourly_sum_mismatch"}]


def test_counts_every_error_but_caps_details_in_row_order():
    frame = pd.concat([table()] * 3, ignore_index=True)
    frame["sale_qty"] = "1e3"
    result = validate_csv(frame)
    # Every row: invalid sale_qty and a duplicate key after the first 180 rows.
    assert result["total_errors"] == len(frame) + 2 * 180
    assert len(result["details"]) == MAX_ERROR_DETAILS
    rows = [error["row"] for error in result["details"]]
    assert rows == sorted(rows)
    assert result["details"][0] == {"row": 2, "column": "sale_qty", "code": "invalid_quantity"}


def test_store_sized_table_validates_quickly():
    # About one store: 406 copies of the 180-row fixture = 73,080 rows, 48 hour columns.
    copies = 406
    frame = pd.concat([table()] * copies, ignore_index=True)
    frame["product_code"] = frame["product_code"] + ":" + (frame.index // 180).astype(str)
    start = time.perf_counter()
    assert validate_csv(frame)["total_errors"] == 0
    frame["sale_qty"] = "-1"
    result = validate_csv(frame)
    elapsed = time.perf_counter() - start
    assert result["total_errors"] == len(frame)
    assert len(result["details"]) == MAX_ERROR_DETAILS
    # Generous ceiling for slow CI runners; 0.4 s per case on the reviewer's laptop.
    assert elapsed < 15


def test_header_errors_come_before_row_errors_and_stop_row_checks():
    frame = table().loc[:2].drop(columns="date")
    frame.loc[0, "sale_qty"] = "bad"
    result = validate_csv(frame)
    assert result == {"total_errors": 1, "details": [{"row": 1, "column": "date", "code": "missing_column"}]}
