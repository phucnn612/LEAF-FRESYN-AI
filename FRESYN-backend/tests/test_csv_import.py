import csv
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from decimal import Decimal
from io import BytesIO, StringIO
from threading import Event

import pytest
from sqlalchemy import delete, event, insert, select, update
from sqlalchemy.exc import IntegrityError

from app.models import CostSetting, Dataset, DatasetProduct, PipelineRun, Product, SalesDaily, SalesHourly, Store
from app.services import csv_import
from app.services.csv_import import ProductUnitConflict, RunInProgress, StoreNotFound, import_csv
from app.services.csv_reader import CsvFileRejected
from app.services.csv_validation import CsvInvalid


def source(*rows):
    stream = StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
    return BytesIO(stream.getvalue().encode())


def row(**changes):
    return {"product_code": "001", "date": "2026-11-01", "sale_qty": "2.5000005", "quantity_unit": "kg", **changes}


@pytest.fixture
def store_id(pg_engine):
    # This service owns its transaction: use committed fixtures and fresh readers.
    with pg_engine.begin() as connection:
        store = connection.execute(insert(Store).values(
            name="CSV import test", timezone="Asia/Ho_Chi_Minh",
        ).returning(Store.id)).scalar_one()
    try:
        yield store
    finally:
        with pg_engine.begin() as connection:
            datasets = select(Dataset.id).where(Dataset.store_id == store)
            products = select(Product.id).where(Product.store_id == store)
            connection.execute(update(Dataset).where(Dataset.store_id == store).values(active_run_id=None, is_active=False))
            for model in (SalesHourly, SalesDaily, DatasetProduct, PipelineRun):
                connection.execute(delete(model).where(model.dataset_id.in_(datasets)))
            connection.execute(delete(CostSetting).where(CostSetting.product_id.in_(products)))
            connection.execute(delete(Dataset).where(Dataset.store_id == store))
            connection.execute(delete(Product).where(Product.store_id == store))
            connection.execute(delete(Store).where(Store.id == store))


def tables(engine, store):
    with engine.connect() as connection:
        datasets = select(Dataset.id).where(Dataset.store_id == store)
        return {
            "dataset": connection.execute(select(Dataset.__table__).where(Dataset.store_id == store)).mappings().all(),
            "product": connection.execute(select(Product.__table__).where(Product.store_id == store)).mappings().all(),
            "run": connection.execute(select(PipelineRun.__table__).where(PipelineRun.dataset_id.in_(datasets))).mappings().all(),
            "daily": connection.execute(select(SalesDaily.__table__).where(SalesDaily.dataset_id.in_(datasets))).mappings().all(),
            "hourly": connection.execute(select(SalesHourly.__table__).where(SalesHourly.dataset_id.in_(datasets))).mappings().all(),
            "snapshot": connection.execute(select(DatasetProduct.__table__).where(DatasetProduct.store_id == store)).mappings().all(),
        }


def publish_fixture(engine, result, *, active=True):
    # Arrange publication history only; production publication belongs to BE-08.
    with engine.begin() as connection:
        connection.execute(update(PipelineRun).where(PipelineRun.id == result.run_id).values(status="succeeded"))
        connection.execute(update(Dataset).where(Dataset.id == result.dataset_id).values(
            active_run_id=result.run_id, is_active=active,
        ))


def test_commits_snapshot_and_queued_run_without_publishing(pg_engine, store_id):
    stream = source(row(product_name="  Táo  "), row(date="2026-11-02", product_name=""))
    result = import_csv(pg_engine, stream, store_id=store_id, file_name="../display-only.csv")
    assert (result.rows, result.products, result.date_min, result.date_max, result.status) == (
        2, 1, date(2026, 11, 1), date(2026, 11, 2), "queued",
    )
    saved = tables(pg_engine, store_id)
    assert len(saved["dataset"]) == len(saved["run"]) == len(saved["product"]) == 1
    assert saved["product"][0]["external_code"] == "001"
    assert saved["dataset"][0]["id"] == result.dataset_id
    assert saved["dataset"][0]["row_count"] == 2
    assert saved["dataset"][0]["file_name"] == "../display-only.csv"
    assert saved["dataset"][0]["file_storage_key"] is None
    assert saved["dataset"][0]["active_run_id"] is None
    assert saved["dataset"][0]["is_active"] is False
    assert saved["run"][0]["id"] == result.run_id
    assert saved["run"][0]["status"] == "queued"
    assert saved["snapshot"][0]["name"] == "Táo"
    assert all(day["sale_qty"] == Decimal("2.500001") and day["stockout_hours"] is None for day in saved["daily"])
    assert saved["hourly"] == []
    assert not stream.closed


@pytest.mark.parametrize("reverse", [False, True])
def test_name_uses_latest_nonblank_date_independent_of_file_order(pg_engine, store_id, reverse):
    rows = [row(date="2026-11-03", product_name=""), row(product_name="Old"),
            row(date="2026-11-02", product_name="New")]
    import_csv(pg_engine, source(*(rows[::-1] if reverse else rows)), store_id=store_id, file_name="names.csv")
    assert tables(pg_engine, store_id)["snapshot"][0]["name"] == "New"


def test_hourly_flags_keep_false_true_and_unknown_and_null_quantities(pg_engine, store_id):
    flags = {f"hour_stockout_{hour:02d}": ("0", "1", "")[hour % 3] for hour in range(24)}
    import_csv(pg_engine, source(row(**flags)), store_id=store_id, file_name="flags.csv")
    saved = tables(pg_engine, store_id)
    hourly = sorted(saved["hourly"], key=lambda item: item["hour"])
    assert len(hourly) == 24
    assert [item["is_stockout"] for item in hourly] == [False, True, None] * 8
    assert all(item["sale_qty"] is None for item in hourly)
    assert saved["daily"][0]["stockout_hours"] is None


def test_hourly_quantities_are_saved_with_decimal_rounding(pg_engine, store_id):
    quantities = {f"hour_sale_{hour:02d}": "0.1000005" for hour in range(24)}
    import_csv(pg_engine, source(row(sale_qty="2.400012", **quantities)), store_id=store_id, file_name="hourly.csv")
    saved = tables(pg_engine, store_id)
    assert len(saved["hourly"]) == 24
    assert all(item["sale_qty"] == Decimal("0.100001") and item["is_stockout"] is None for item in saved["hourly"])
    assert abs(sum(item["sale_qty"] for item in saved["hourly"]) - saved["daily"][0]["sale_qty"]) <= Decimal("0.0000135")


@pytest.mark.parametrize("status", ["queued", "running"])
def test_rejects_in_progress_without_writes(pg_engine, store_id, status):
    first = import_csv(pg_engine, source(row()), store_id=store_id, file_name="first.csv")
    with pg_engine.begin() as connection:
        connection.execute(update(PipelineRun).where(PipelineRun.id == first.run_id).values(status=status))
    before = tables(pg_engine, store_id)
    with pytest.raises(RunInProgress):
        import_csv(pg_engine, source(row(product_code="new")), store_id=store_id, file_name="blocked.csv")
    assert tables(pg_engine, store_id) == before


@pytest.mark.parametrize("published, active", [(True, True), (True, False), (False, False)])
def test_unit_conflict_uses_only_published_history(pg_engine, store_id, published, active):
    first = import_csv(pg_engine, source(row()), store_id=store_id, file_name="first.csv")
    if published:
        publish_fixture(pg_engine, first, active=active)
    else:
        with pg_engine.begin() as connection:
            connection.execute(update(PipelineRun).where(PipelineRun.id == first.run_id).values(status="failed"))
    before = tables(pg_engine, store_id)
    if published:
        with pytest.raises(ProductUnitConflict) as error:
            import_csv(pg_engine, source(row(quantity_unit="KG")), store_id=store_id, file_name="conflict.csv")
        assert error.value.total_conflicts == 1
        assert error.value.details == [{"product_code": "001", "existing_unit": "kg", "incoming_unit": "KG"}]
        assert tables(pg_engine, store_id) == before
    else:
        import_csv(pg_engine, source(row(quantity_unit="KG")), store_id=store_id, file_name="accepted.csv")
        assert len(tables(pg_engine, store_id)["product"]) == 1


def test_repeat_upload_reuses_identity_and_costs_and_preserves_active(pg_engine, store_id):
    first = import_csv(pg_engine, source(row()), store_id=store_id, file_name="first.csv")
    publish_fixture(pg_engine, first)
    product_id = tables(pg_engine, store_id)["product"][0]["id"]
    with pg_engine.begin() as connection:
        connection.execute(insert(CostSetting).values(product_id=product_id, cost_over=2, cost_under=3))
    second = import_csv(pg_engine, source(row()), store_id=store_id, file_name="repeat.csv")
    saved = tables(pg_engine, store_id)
    assert len(saved["product"]) == 1
    assert second.dataset_id != first.dataset_id and second.run_id != first.run_id
    original = next(item for item in saved["dataset"] if item["id"] == first.dataset_id)
    assert original["is_active"] is True and original["active_run_id"] == first.run_id
    assert len({item["file_sha256"] for item in saved["dataset"]}) == 1
    with pg_engine.connect() as connection:
        cost = connection.execute(select(CostSetting.cost_over, CostSetting.cost_under).where(CostSetting.product_id == product_id)).one()
    assert tuple(cost) == (Decimal("2.0000"), Decimal("3.0000"))


def test_product_absent_from_active_still_checks_old_published_snapshot(pg_engine, store_id):
    old = import_csv(pg_engine, source(row()), store_id=store_id, file_name="old.csv")
    publish_fixture(pg_engine, old, active=False)
    current = import_csv(pg_engine, source(row(product_code="002")), store_id=store_id, file_name="current.csv")
    publish_fixture(pg_engine, current)
    before = tables(pg_engine, store_id)
    with pytest.raises(ProductUnitConflict):
        import_csv(pg_engine, source(row(quantity_unit="g")), store_id=store_id, file_name="reappears.csv")
    assert tables(pg_engine, store_id) == before


def test_conflicts_are_sorted_counted_and_capped_at_100(pg_engine, store_id):
    rows = [row(product_code=f"{code:03d}") for code in range(105)]
    old = import_csv(pg_engine, source(*rows), store_id=store_id, file_name="old.csv")
    publish_fixture(pg_engine, old)
    before = tables(pg_engine, store_id)
    changed = [dict(item, quantity_unit="g") for item in reversed(rows)]
    with pytest.raises(ProductUnitConflict) as error:
        import_csv(pg_engine, source(*changed), store_id=store_id, file_name="conflicts.csv")
    assert error.value.total_conflicts == 105
    assert len(error.value.details) == 100
    assert [item["product_code"] for item in error.value.details] == [f"{code:03d}" for code in range(100)]
    assert tables(pg_engine, store_id) == before


def test_rolls_back_products_snapshot_and_sales_on_mid_import_error(pg_engine, store_id, monkeypatch):
    original = csv_import._insert_batches

    def fail_after_daily(connection, model, rows):
        if model is SalesHourly:
            raise RuntimeError("Simulated write failure after daily rows")
        original(connection, model, rows)

    monkeypatch.setattr(csv_import, "_insert_batches", fail_after_daily)
    with pytest.raises(RuntimeError, match="Simulated write failure"):
        import_csv(pg_engine, source(row()), store_id=store_id, file_name="rollback.csv")
    assert all(not rows for rows in tables(pg_engine, store_id).values())


@pytest.mark.parametrize("stream, error", [
    (b"product_code,date,sale_qty,quantity_unit\n001,2026-11-01,-1,kg\n", CsvInvalid),
    (b"\xff", CsvFileRejected),
])
def test_invalid_csv_never_opens_database(stream, error):
    with pytest.raises(error):
        import_csv(None, BytesIO(stream), store_id=1, file_name="invalid.csv")


def test_missing_store_writes_nothing(pg_engine, store_id):
    with pytest.raises(StoreNotFound):
        import_csv(pg_engine, source(row()), store_id=-1, file_name="missing.csv")
    assert all(not rows for rows in tables(pg_engine, store_id).values())


def test_two_uploads_compete_for_same_store_lock(pg_engine, store_id):
    attempts = {"first.csv": Event(), "second.csv": Event()}

    def observe_lock(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement:
            attempts[connection.info["upload_name"]].set()

    def upload(name):
        # Tag each thread's connection without changing production service code.
        def tag(connection):
            connection.info["upload_name"] = name

        # Each derived engine shares the pool, with its own connection event.
        worker_engine = pg_engine.execution_options()
        event.listen(worker_engine, "engine_connect", tag)
        event.listen(worker_engine, "before_cursor_execute", observe_lock)
        try:
            return import_csv(worker_engine, source(row(product_code=name)), store_id=store_id, file_name=name)
        except RunInProgress:
            return "blocked"
        finally:
            event.remove(worker_engine, "engine_connect", tag)
            event.remove(worker_engine, "before_cursor_execute", observe_lock)

    with pg_engine.connect() as blocker:
        transaction = blocker.begin()
        blocker.execute(select(Store.id).where(Store.id == store_id).with_for_update())
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(upload, name) for name in attempts]
            try:
                # Both requests reach the lock while it is held; no sleeps.
                assert all(attempt.wait(10) for attempt in attempts.values())
            finally:
                transaction.rollback()
            results = [future.result(timeout=15) for future in futures]
    assert results.count("blocked") == 1
    accepted = next(result for result in results if result != "blocked")
    saved = tables(pg_engine, store_id)
    assert len(saved["dataset"]) == len(saved["run"]) == len(saved["product"]) == 1
    assert saved["dataset"][0]["id"] == accepted.dataset_id
    assert saved["run"][0]["status"] == "queued"


def test_run_created_while_upload_waits_is_rechecked(pg_engine, store_id):
    attempting = Event()

    def observe(connection, cursor, statement, parameters, context, executemany):
        if "FOR UPDATE" in statement:
            attempting.set()

    worker_engine = pg_engine.execution_options()
    event.listen(worker_engine, "before_cursor_execute", observe)
    try:
        with pg_engine.connect() as blocker:
            transaction = blocker.begin()
            blocker.execute(select(Store.id).where(Store.id == store_id).with_for_update())
            with ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(import_csv, worker_engine, source(row()), store_id=store_id, file_name="waiting.csv")
                try:
                    assert attempting.wait(10)
                    dataset = blocker.execute(insert(Dataset).values(
                        store_id=store_id, file_name="competing.csv", file_sha256="a" * 64,
                        row_count=1, date_min=date(2026, 11, 1), date_max=date(2026, 11, 1),
                    ).returning(Dataset.id)).scalar_one()
                    blocker.execute(insert(PipelineRun).values(dataset_id=dataset, status="queued"))
                    transaction.commit()
                finally:
                    if transaction.is_active:
                        transaction.rollback()
                with pytest.raises(RunInProgress):
                    future.result(timeout=15)
        saved = tables(pg_engine, store_id)
        assert len(saved["dataset"]) == len(saved["run"]) == 1
        assert saved["product"] == saved["daily"] == []
    finally:
        event.remove(worker_engine, "before_cursor_execute", observe)


def test_database_error_after_snapshot_rolls_back_and_preserves_published(pg_engine, store_id):
    first = import_csv(pg_engine, source(row()), store_id=store_id, file_name="published.csv")
    publish_fixture(pg_engine, first)
    before = tables(pg_engine, store_id)

    def invalid_run(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO pipeline_run"):
            # Make the real CHECK constraint reject the final write.
            parameters["status"] = "invalid"

    event.listen(pg_engine, "before_cursor_execute", invalid_run)
    try:
        with pytest.raises(IntegrityError):
            import_csv(pg_engine, source(row(product_code="new")), store_id=store_id, file_name="rejected.csv")
    finally:
        event.remove(pg_engine, "before_cursor_execute", invalid_run)
    assert tables(pg_engine, store_id) == before


def test_batch_boundary_and_distinct_product_identities(pg_engine, store_id):
    import_csv(pg_engine, source(*(row(product_code=f"{code:04d}") for code in range(1001))),
               store_id=store_id, file_name="batches.csv")
    saved = tables(pg_engine, store_id)
    assert len(saved["product"]) == len(saved["snapshot"]) == len(saved["daily"]) == 1001
    identities = {item["external_code"]: item["id"] for item in saved["product"]}
    assert set(identities) == {f"{code:04d}" for code in range(1001)}
    assert {item["product_id"] for item in saved["daily"]} == set(identities.values())


def test_store_isolation_for_codes_units_and_processing_runs(pg_engine, store_id):
    with pg_engine.begin() as connection:
        other = connection.execute(insert(Store).values(
            name="Other CSV test store", timezone="Asia/Ho_Chi_Minh",
        ).returning(Store.id)).scalar_one()
    try:
        first = import_csv(pg_engine, source(row()), store_id=other, file_name="other.csv")
        # A queued run in another store neither blocks nor supplies unit history.
        own = import_csv(pg_engine, source(row(quantity_unit="g")), store_id=store_id, file_name="own.csv")
        assert first.run_id != own.run_id
        assert tables(pg_engine, other)["product"][0]["id"] != tables(pg_engine, store_id)["product"][0]["id"]
        assert tables(pg_engine, store_id)["snapshot"][0]["unit"] == "g"
    finally:
        with pg_engine.begin() as connection:
            datasets = select(Dataset.id).where(Dataset.store_id == other)
            for model in (SalesHourly, SalesDaily, DatasetProduct, PipelineRun):
                connection.execute(delete(model).where(model.dataset_id.in_(datasets)))
            connection.execute(delete(Dataset).where(Dataset.store_id == other))
            connection.execute(delete(Product).where(Product.store_id == other))
            connection.execute(delete(Store).where(Store.id == other))
