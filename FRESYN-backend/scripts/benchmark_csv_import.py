"""Opt-in synthetic CSV benchmark; DB writes require the isolated test role/DB."""

import argparse
import csv
from datetime import date, timedelta
import gc
from io import BytesIO, StringIO
import json
import os
import platform
from statistics import median
from time import perf_counter

from sqlalchemy import create_engine, delete, func, insert, select, text
from sqlalchemy.engine import make_url

from app.models import Dataset, DatasetProduct, PipelineRun, Product, SalesDaily, SalesHourly, Store
from app.services.csv_import import import_csv
from app.services.csv_reader import read_csv
from app.services.csv_validation import CsvInvalid, validate_and_adapt


def make_csv(rows: int, *, invalid: bool) -> bytes:
    stream = StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["product_code", "date", "sale_qty", "quantity_unit", "product_name"]
                    + [f"hour_sale_{hour:02d}" for hour in range(24)]
                    + [f"hour_stockout_{hour:02d}" for hour in range(24)])
    start = date(2025, 1, 1)
    for index in range(rows):
        writer.writerow([f"{index // 365:05d}", (start + timedelta(days=index % 365)).isoformat(),
                         "-1" if invalid else "24", "kg", "Synthetic product"] + ["1"] * 24 + ["0"] * 24)
    return stream.getvalue().encode()


def measure(content: bytes, repeats: int, *, invalid: bool, rows: int) -> dict:
    readings, adapters, totals = [], [], []
    for _ in range(repeats):
        gc.collect()
        start = perf_counter()
        parsed = read_csv(BytesIO(content))
        read_finished = perf_counter()
        try:
            data = validate_and_adapt(parsed)
        except CsvInvalid as error:
            if not invalid or error.total_errors != rows or len(error.details) != min(100, rows):
                raise AssertionError("Unexpected validation errors") from error
        else:
            assert not invalid and len(data.daily) == rows and len(data.hourly) == rows * 24
            del data
        finished = perf_counter()
        readings.append(read_finished - start)
        adapters.append(finished - read_finished)
        totals.append(finished - start)
        del parsed
    return {"bytes": len(content), "read_seconds": readings,
            "validate_adapt_seconds": adapters, "total_seconds": totals,
            "median_total_seconds": median(totals), "total_errors": rows if invalid else 0}


def measure_import(content: bytes, rows: int) -> dict:
    raw_url = os.environ.get("FRESYN_TEST_DATABASE_URL", "")
    url = make_url(raw_url)
    if url.drivername != "postgresql+psycopg" or url.database != "fresyn_test" or url.username != "fresyn_test":
        raise ValueError("Set FRESYN_TEST_DATABASE_URL to the separate fresyn_test database/role")
    engine = create_engine(url)
    store_id = None
    try:
        with engine.begin() as connection:
            identity = connection.execute(text("SELECT current_database(), current_user")).one()
            if tuple(identity) != ("fresyn_test", "fresyn_test"):
                raise ValueError("Connected database/role is not fresyn_test")
            version = connection.execute(text("SHOW server_version")).scalar_one()
            store_id = connection.execute(insert(Store).values(
                name="BE-06 synthetic benchmark", timezone="Asia/Ho_Chi_Minh",
            ).returning(Store.id)).scalar_one()
        gc.collect()
        start = perf_counter()
        result = import_csv(engine, BytesIO(content), store_id=store_id, file_name="synthetic-benchmark.csv")
        elapsed = perf_counter() - start
        with engine.connect() as connection:
            daily = connection.execute(select(func.count()).select_from(SalesDaily).where(SalesDaily.dataset_id == result.dataset_id)).scalar_one()
            hourly = connection.execute(select(func.count()).select_from(SalesHourly).where(SalesHourly.dataset_id == result.dataset_id)).scalar_one()
        assert daily == rows and hourly == rows * 24
        return {"total_seconds": elapsed, "daily_rows": daily, "hourly_rows": hourly, "postgresql": version}
    finally:
        # Remove only this script's store and snapshot; never truncate shared tables.
        if store_id is not None:
            with engine.begin() as connection:
                datasets = select(Dataset.id).where(Dataset.store_id == store_id)
                for model in (SalesHourly, SalesDaily, DatasetProduct, PipelineRun):
                    connection.execute(delete(model).where(model.dataset_id.in_(datasets)))
                connection.execute(delete(Dataset).where(Dataset.store_id == store_id))
                connection.execute(delete(Product).where(Product.store_id == store_id))
                connection.execute(delete(Store).where(Store.id == store_id))
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=73_000)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--import-db", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.rows <= 100_000 or args.repeats < 1:
        parser.error("rows must be 1..100000; repeats must be positive")
    valid = make_csv(args.rows, invalid=False)
    invalid = make_csv(args.rows, invalid=True)
    report = {"python": platform.python_version(), "platform": platform.platform(),
              "rows": args.rows, "columns": 53, "repeats": args.repeats,
              "valid": measure(valid, args.repeats, invalid=False, rows=args.rows),
              "invalid": measure(invalid, args.repeats, invalid=True, rows=args.rows)}
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)
    if args.import_db:
        print(json.dumps({"import": measure_import(valid, args.rows)}, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
