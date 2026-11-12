"""PostgreSQL fixtures use an explicit, separate test database."""

from datetime import date
from decimal import Decimal
import os
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace

import pytest
from sqlalchemy import create_engine, insert, text
from sqlalchemy.engine import make_url

from app.models import Dataset, DatasetProduct, PipelineRun, Product, RunProduct, SalesDaily, Store


@pytest.fixture(scope="session")
def pg_engine():
    raw_url = os.environ.get("FRESYN_TEST_DATABASE_URL")
    if not raw_url:
        if os.environ.get("CI") == "true":
            raise pytest.UsageError("CI requires FRESYN_TEST_DATABASE_URL; PostgreSQL tests must not be skipped")
        pytest.skip("Set FRESYN_TEST_DATABASE_URL to run PostgreSQL integration tests")
    url = make_url(raw_url)
    if url.drivername != "postgresql+psycopg" or url.database != "fresyn_test" or url.username != "fresyn_test":
        raise pytest.UsageError("PostgreSQL tests require the fresyn_test database and role via postgresql+psycopg")

    engine = create_engine(url, pool_pre_ping=True)
    try:
        with engine.connect() as connection:
            identity = connection.execute(text("SELECT current_database(), current_user")).one()
            if tuple(identity) != ("fresyn_test", "fresyn_test"):
                raise pytest.UsageError("Connected database/role is not fresyn_test")
        # Apply the real migration rather than creating tables from models.
        subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=Path(__file__).resolve().parents[1],
            env={**os.environ, "DATABASE_URL": raw_url}, check=True,
        )
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db(pg_engine):
    with pg_engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()


@pytest.fixture
def graph(db):
    """Two stores and multiple snapshots expose incorrect composite FK links."""
    def new_id(model, **values):
        return db.execute(insert(model).values(**values).returning(model.id)).scalar_one()

    store = new_id(Store, name="Test store", timezone="Asia/Ho_Chi_Minh")
    other_store = new_id(Store, name="Other test store", timezone="Asia/Ho_Chi_Minh")
    day = date(2026, 11, 1)

    def dataset(store_id):
        return new_id(
            Dataset, store_id=store_id, file_name="test.csv", file_sha256="a" * 64,
            row_count=1, date_min=day, date_max=day,
        )

    first = dataset(store)
    second = dataset(store)
    other = dataset(other_store)
    product = new_id(Product, store_id=store, external_code="001")
    other_product = new_id(Product, store_id=other_store, external_code="001")
    for dataset_id, product_id, store_id in (
        (first, product, store), (second, product, store), (other, other_product, other_store),
    ):
        db.execute(insert(DatasetProduct).values(
            dataset_id=dataset_id, product_id=product_id, store_id=store_id, unit="kg",
        ))
    run = new_id(PipelineRun, dataset_id=first, status="succeeded")
    second_run = new_id(PipelineRun, dataset_id=second, status="succeeded")
    for run_id, dataset_id in ((run, first), (second_run, second)):
        db.execute(insert(RunProduct).values(
            run_id=run_id, dataset_id=dataset_id, product_id=product, result_status="available",
        ))
    db.execute(insert(SalesDaily).values(
        dataset_id=first, product_id=product, sales_date=day, sale_qty=Decimal("2.400012"),
    ))
    return SimpleNamespace(
        store=store, other_store=other_store, dataset=first, second_dataset=second,
        other_dataset=other, product=product, other_product=other_product,
        run=run, second_run=second_run, day=day,
    )
