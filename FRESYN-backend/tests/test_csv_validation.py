import csv
from datetime import date
from decimal import Decimal, getcontext, localcontext
from io import BytesIO, StringIO
from pathlib import Path

from fresyn_ml.data import validate_csv
import pandas as pd
import pytest

from app.services import csv_validation
from app.services.csv_reader import read_csv
from app.services.csv_validation import CsvInvalid, validate_and_adapt


def parsed(rows):
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return read_csv(BytesIO(stream.getvalue().encode()))


def row(**changes):
    return {"product_code": "001", "date": "2026-11-01", "sale_qty": "2.5", "quantity_unit": "kg", **changes}


def test_calls_shared_validator_on_source_strings_then_converts(monkeypatch):
    calls = []

    def capture(frame):
        calls.append(frame.copy())
        return validate_csv(frame)

    monkeypatch.setattr(csv_validation, "validate_csv", capture)
    source = parsed([row(product_code=" 001 ", sale_qty=" 2.5000005 ", product_name="NA")])
    result = validate_and_adapt(source)
    assert len(calls) == 1
    assert calls[0].iloc[0]["product_code"] == " 001 "
    assert calls[0].iloc[0]["sale_qty"] == " 2.5000005 "
    assert result.daily.iloc[0].to_dict() == {
        "product_code": "001", "date": date(2026, 11, 1), "sale_qty": Decimal("2.500001"),
        "quantity_unit": "kg", "product_name": "NA",
    }
    assert result.hourly.empty
    assert result.file_sha256 == source.file_sha256


@pytest.mark.parametrize("name", ["", "  ", None])
def test_optional_name_stays_none(name):
    values = row()
    if name is not None:
        values["product_name"] = name
    assert validate_and_adapt(parsed([values])).daily.iloc[0]["product_name"] is None


@pytest.mark.parametrize("changes", [
    {"sale_qty": "1e3"}, {"date": "2026-02-30"}, {"quantity_unit": ""},
    {"ignored_price": "20"}, {"hour_sale_00": "1"},
])
def test_preserves_ml_error_payload(changes):
    source = parsed([row(**changes)])
    expected = validate_csv(pd.DataFrame(source.rows, columns=source.columns, dtype=str))
    with pytest.raises(CsvInvalid) as error:
        validate_and_adapt(source)
    assert error.value.total_errors == expected["total_errors"]
    assert error.value.details == expected["details"]


def test_duplicate_keys_use_trimmed_code_and_error_row():
    with pytest.raises(CsvInvalid) as error:
        validate_and_adapt(parsed([row(), row(product_code=" 001 ")]))
    assert error.value.details == [{"row": 3, "column": "date", "code": "duplicate_product_date"}]


def test_header_only_uses_shared_empty_table_error():
    source = read_csv(BytesIO(b"product_code,date,sale_qty,quantity_unit\n"))
    with pytest.raises(CsvInvalid) as error:
        validate_and_adapt(source)
    assert error.value.details == [{"row": 1, "column": "", "code": "empty_table"}]


def test_counts_all_errors_but_keeps_only_100_details():
    with pytest.raises(CsvInvalid) as error:
        validate_and_adapt(parsed([row(product_code=str(i), sale_qty="-1") for i in range(120)]))
    assert error.value.total_errors == 120
    assert len(error.value.details) == 100
    assert error.value.details[0]["row"] == 2
    assert error.value.details[-1]["row"] == 101


def test_stockout_only_preserves_three_states_and_missing_hourly_sales():
    values = row()
    values.update({f"hour_stockout_{hour:02d}": "" for hour in range(24)})
    values["hour_stockout_01"] = "0"
    values["hour_stockout_02"] = "1"
    result = validate_and_adapt(parsed([values]))
    assert len(result.hourly) == 24
    assert result.hourly["sale_qty"].tolist() == [None] * 24
    assert result.hourly["is_stockout"].tolist()[:3] == [None, False, True]


def test_rounds_after_raw_hourly_sum_validation():
    values = row(sale_qty="2.400012")
    values.update({f"hour_sale_{hour:02d}": "0.1000005" for hour in range(24)})
    result = validate_and_adapt(parsed([values]))
    assert result.daily.iloc[0]["sale_qty"] == Decimal("2.400012")
    assert sum(result.hourly["sale_qty"]) == Decimal("2.400024")
    assert result.hourly["is_stockout"].tolist() == [None] * 24


@pytest.mark.parametrize("daily,valid", [
    ("2.400001000000000000000000000024", True),
    ("2.400001000000000000000000000025", False),
])
def test_raw_sum_boundary_preserves_more_than_28_digits(daily, valid):
    values = row(sale_qty=daily)
    values.update({f"hour_sale_{hour:02d}": "0.100000000000000000000000000001" for hour in range(24)})
    original_precision = getcontext().prec
    if valid:
        validate_and_adapt(parsed([values]))
    else:
        with pytest.raises(CsvInvalid) as error:
            validate_and_adapt(parsed([values]))
        assert error.value.details == [{"row": 2, "column": "sale_qty", "code": "hourly_sum_mismatch"}]
    assert getcontext().prec == original_precision


@pytest.mark.parametrize("value,expected", [
    ("0.0000004", "0.000000"), ("0.0000005", "0.000001"),
    ("99999999999999.9999994", "99999999999999.999999"),
])
def test_storage_rounding_boundaries_do_not_depend_on_global_precision(value, expected):
    with localcontext() as context:
        context.prec = 7
        result = validate_and_adapt(parsed([row(sale_qty=value)]))
        assert result.daily.iloc[0]["sale_qty"] == Decimal(expected)
        assert context.prec == 7


@pytest.mark.parametrize("value", ["100000000000000", "99999999999999.9999995", "9" * 100])
def test_rejects_storage_overflow_including_rounding_carry(value):
    with pytest.raises(CsvInvalid) as error:
        validate_and_adapt(parsed([row(sale_qty=value)]))
    assert error.value.details == [{"row": 2, "column": "sale_qty", "code": "quantity_out_of_range"}]


def test_reports_daily_and_hourly_storage_overflow_without_returning_partial_data():
    values = row(sale_qty="100000000000000")
    values.update({f"hour_sale_{hour:02d}": "0" for hour in range(24)})
    values["hour_sale_00"] = values["sale_qty"]
    with pytest.raises(CsvInvalid) as error:
        validate_and_adapt(parsed([values]))
    assert error.value.total_errors == 2
    assert error.value.details == [
        {"row": 2, "column": "sale_qty", "code": "quantity_out_of_range"},
        {"row": 2, "column": "hour_sale_00", "code": "quantity_out_of_range"},
    ]


def test_counts_all_storage_errors_and_caps_details():
    with pytest.raises(CsvInvalid) as error:
        validate_and_adapt(parsed([
            row(product_code=str(i), sale_qty="100000000000000") for i in range(120)
        ]))
    assert error.value.total_errors == 120
    assert len(error.value.details) == 100
    assert error.value.details[-1] == {"row": 101, "column": "sale_qty", "code": "quantity_out_of_range"}


def test_official_fixture_passes_through_shared_validation_and_adapter():
    fixture = Path(__file__).resolve().parents[2] / "FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv"
    with fixture.open("rb") as source:
        result = validate_and_adapt(read_csv(source))
    assert len(result.daily) == 180
    assert len(result.hourly) == 180 * 24
    assert all(isinstance(value, Decimal) for value in result.daily["sale_qty"])
    assert all(isinstance(value, date) for value in result.daily["date"])
