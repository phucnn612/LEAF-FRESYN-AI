"""Shared ML validation followed by conversion to PostgreSQL input types."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext

from fresyn_ml.data import MAX_ERROR_DETAILS, validate_csv
import pandas as pd

from app.services.csv_reader import ParsedCsv

QUANTITY_COLUMNS = ("sale_qty",) + tuple(f"hour_sale_{hour:02d}" for hour in range(24))
DAILY_COLUMNS = ("product_code", "date", "sale_qty", "quantity_unit", "product_name")
HOURLY_COLUMNS = ("product_code", "date", "hour", "sale_qty", "is_stockout")
QUANTITY_STEP = Decimal("0.000001")
QUANTITY_LIMIT = Decimal("100000000000000")


class CsvInvalid(ValueError):
    """Validation details for a future csv_invalid response; no HTTP dependency."""

    def __init__(self, total_errors: int, details: list[dict[str, object]]):
        self.total_errors = total_errors
        self.details = details
        super().__init__(f"CSV validation failed: {total_errors} errors")


@dataclass
class ValidatedCsv:
    daily: pd.DataFrame
    hourly: pd.DataFrame
    file_sha256: str


def _quantity(raw: str) -> Decimal:
    value = Decimal(raw.strip())
    if value >= QUANTITY_LIMIT:
        raise OverflowError("quantity_out_of_range")
    rounded = value.quantize(QUANTITY_STEP, rounding=ROUND_HALF_UP)
    if rounded >= QUANTITY_LIMIT:
        raise OverflowError("quantity_out_of_range")
    return rounded


def validate_and_adapt(parsed: ParsedCsv) -> ValidatedCsv:
    """Validate source strings before rounding; return dates/Decimals/bool/None.

    Does not access a database, infer selling hours or run an ML pipeline.
    """
    frame = pd.DataFrame(parsed.rows, columns=parsed.columns, dtype=str)
    daily, hourly = [], []
    total_errors = 0
    details = []
    with localcontext() as context:
        # numeric(20,6) plus a possible overflow carry fits within 28 digits.
        # The shared validator separately handles exact source-sum precision.
        context.prec = 28
        validation = validate_csv(frame)
        if validation["total_errors"]:
            raise CsvInvalid(validation["total_errors"], validation["details"])

        has_hourly_sales = "hour_sale_00" in frame
        has_stockout = "hour_stockout_00" in frame
        quantity_columns = [column for column in QUANTITY_COLUMNS if column in frame]
        for row_number, values in enumerate(parsed.rows, start=2):
            row = dict(zip(parsed.columns, values))
            quantities = {}
            for column in quantity_columns:
                try:
                    quantities[column] = _quantity(row[column])
                except OverflowError:
                    total_errors += 1
                    if len(details) < MAX_ERROR_DETAILS:
                        details.append({"row": row_number, "column": column, "code": "quantity_out_of_range"})
            if total_errors:
                continue
            product_code = row["product_code"].strip()
            sales_date = date.fromisoformat(row["date"].strip())
            daily.append((
                product_code, sales_date, quantities["sale_qty"], row["quantity_unit"].strip(),
                row.get("product_name", "").strip() or None,
            ))
            if has_hourly_sales or has_stockout:
                for hour in range(24):
                    flag = row[f"hour_stockout_{hour:02d}"].strip() if has_stockout else ""
                    hourly.append((
                        product_code, sales_date, hour,
                        quantities[f"hour_sale_{hour:02d}"] if has_hourly_sales else None,
                        {"": None, "0": False, "1": True}[flag],
                    ))
    if total_errors:
        raise CsvInvalid(total_errors, details)
    # object dtype prevents pandas from turning Python dates/None into timestamps/NaN.
    return ValidatedCsv(
        pd.DataFrame(daily, columns=DAILY_COLUMNS, dtype=object),
        pd.DataFrame(hourly, columns=HOURLY_COLUMNS, dtype=object), parsed.file_sha256,
    )
