from pathlib import Path

import pandas as pd

from fresyn_ml.data import validate_csv

FIXTURE = Path(__file__).parent / "fixtures" / "freshretailnet_train_sample.csv"


def table() -> pd.DataFrame:
    return pd.read_csv(FIXTURE, dtype=str, keep_default_na=False)


def test_official_source_fixture_is_valid():
    frame = table()
    assert len(frame) == 180
    assert validate_csv(frame) == []


def test_rejects_invalid_row_and_preserves_location():
    frame = table()
    frame.loc[0, "sale_qty"] = "-1"
    frame.loc[0, "hour_stockout_06"] = "unknown"
    frame.loc[1, "date"] = frame.loc[0, "date"]
    frame.loc[2, "hour_sale_12"] = "99"
    errors = validate_csv(frame)
    assert {("invalid_quantity", 2, "sale_qty"),
            ("invalid_stockout", 2, "hour_stockout_06"),
            ("duplicate_product_date", 3, "date"),
            ("hourly_sum_mismatch", 4, "sale_qty")} <= {
                (error["code"], error["row"], error["column"]) for error in errors
            }


def test_daily_only_and_unknown_stock_signal_are_allowed():
    frame = table().loc[:0, ["product_code", "date", "sale_qty", "quantity_unit"]]
    assert validate_csv(frame) == []
    frame["hour_stockout_00"] = ""
    assert any(error["code"] == "missing_hour_column" for error in validate_csv(frame))


def test_missing_required_and_bad_calendar_date():
    frame = table().loc[:0].copy()
    frame.loc[0, "date"] = "2024-02-30"
    assert {error["code"] for error in validate_csv(frame)} == {"invalid_date"}
    assert any(error["code"] == "missing_column" for error in validate_csv(frame.drop(columns="quantity_unit")))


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
    assert validate_csv(mapped.astype(str)) == []


def test_rejects_changed_unit_and_unrecognized_column():
    frame = table().loc[:1].copy()
    frame.loc[1, "quantity_unit"] = "kg"
    frame["ignored_price"] = "10"
    assert {error["code"] for error in validate_csv(frame)} == {
        "inconsistent_unit", "unsupported_column"
    }
