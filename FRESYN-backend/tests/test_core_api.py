import asyncio
import hashlib
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete, event, func, insert, select, update
from sqlalchemy.exc import DBAPIError

from app.config import Settings, get_settings
from app.dependencies import get_engine, get_runtime, get_store_id
from app.main import api as app
from app.models import (CostSetting, Dataset, DatasetProduct, ForecastQuantile, PipelineRun, Product,
                        RecoveredDemand, RunProduct, SalesDaily, SalesHourly, Store)
from app.routers import datasets as datasets_router
from app.services import csv_import, import_budget
from app.services.stores import create_store
from app.services.import_budget import ImportTimedOut

CSV = b"product_code,date,sale_qty,quantity_unit,product_name\n001,2026-11-01,2.5,kg,Apple\n"


@pytest.fixture
def api(pg_engine, monkeypatch):
    stores = []

    def store():
        store_id = create_store(pg_engine, name="API test store", timezone="Asia/Ho_Chi_Minh")
        stores.append(store_id)
        return store_id

    own, other = store(), store()

    def seed(*, store_id=own, status="succeeded", active=True, code="001", name="Old", unit="kg"):
        with pg_engine.begin() as connection:
            dataset = connection.execute(insert(Dataset).values(store_id=store_id, file_name="seed.csv",
                file_sha256="a" * 64, row_count=2, date_min=date(2026, 11, 1), date_max=date(2026, 11, 2))
                .returning(Dataset.id)).scalar_one()
            product = connection.execute(select(Product.id).where(Product.store_id == store_id, Product.external_code == code)).scalar_one_or_none()
            if product is None:
                product = connection.execute(insert(Product).values(store_id=store_id, external_code=code).returning(Product.id)).scalar_one()
            connection.execute(insert(DatasetProduct).values(dataset_id=dataset, store_id=store_id, product_id=product, name=name, unit=unit))
            connection.execute(insert(SalesDaily), [
                {"dataset_id": dataset, "product_id": product, "sales_date": date(2026, 11, day), "sale_qty": Decimal("2.5")}
                for day in (1, 2)])
            run = connection.execute(insert(PipelineRun).values(dataset_id=dataset, status=status).returning(PipelineRun.id)).scalar_one()
            if status == "succeeded":
                connection.execute(insert(RunProduct).values(run_id=run, dataset_id=dataset, product_id=product,
                    result_status="unavailable", warnings=["insufficient_forecast_data"]))
            if active:
                connection.execute(update(Dataset).where(Dataset.id == dataset).values(is_active=True, active_run_id=run))
        return SimpleNamespace(dataset=dataset, product=product, run=run)

    app.dependency_overrides[get_engine] = lambda: pg_engine
    app.dependency_overrides[get_store_id] = lambda: own
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, store_id=own)
    # These regression tests isolate HTTP/import; BE-08 tests run the real executor.
    monkeypatch.setattr("app.main.get_settings", lambda: Settings(_env_file=None))
    app.dependency_overrides[get_runtime] = lambda: SimpleNamespace(submit=lambda run_id: None, ensure_owner=lambda: None)
    try:
        with TestClient(app, raise_server_exceptions=False) as client:
            yield SimpleNamespace(client=client, engine=pg_engine, store=own, other=other, seed=seed)
    finally:
        app.dependency_overrides.clear()
        with pg_engine.begin() as connection:
            datasets = select(Dataset.id).where(Dataset.store_id.in_(stores))
            products = select(Product.id).where(Product.store_id.in_(stores))
            connection.execute(update(Dataset).where(Dataset.store_id.in_(stores)).values(is_active=False, active_run_id=None))
            for model in (ForecastQuantile, RecoveredDemand, RunProduct, SalesHourly, SalesDaily, DatasetProduct, PipelineRun):
                connection.execute(delete(model).where(model.dataset_id.in_(datasets)))
            connection.execute(delete(CostSetting).where(CostSetting.product_id.in_(products)))
            connection.execute(delete(Dataset).where(Dataset.store_id.in_(stores)))
            connection.execute(delete(Product).where(Product.store_id.in_(stores)))
            connection.execute(delete(Store).where(Store.id.in_(stores)))


def upload(api, content=CSV, filename="sales.csv"):
    return api.client.post("/api/v1/datasets", files={"file": (filename, content, "text/csv")})


def count_datasets(api):
    with api.engine.connect() as connection:
        return connection.execute(select(func.count()).select_from(Dataset).where(Dataset.store_id == api.store)).scalar_one()


def test_upload_and_read_committed_queued_status(api):
    response = upload(api)
    assert response.status_code == 202, response.text
    accepted = response.json()
    assert accepted["summary"] == {"rows": 1, "products": 1, "date_min": "2026-11-01", "date_max": "2026-11-01"}
    status = api.client.get(f'/api/v1/datasets/{accepted["dataset_id"]}')
    assert status.status_code == 200
    assert status.json()["run"] == {"run_id": accepted["run_id"], "status": "queued", "step": None,
                                    "started_at": None, "finished_at": None, "error": None}
    assert status.json()["is_active"] is False and status.json()["active_run_id"] is None
    assert api.client.get("/api/v1/datasets/active").json()["error"]["code"] == "run_not_ready"
    assert upload(api).status_code == 409
    assert count_datasets(api) == 1


@pytest.mark.parametrize("content, status, code", [
    (b"\xff", 400, "file_rejected"),
    (b"a,a\n1,2\n", 400, "file_rejected"),
    (CSV.replace(b"2.5", b"-1"), 422, "csv_invalid"),
    (CSV.replace(b"2.5", b"100000000000000"), 422, "csv_invalid"),
])
def test_upload_rejection_does_not_write(api, content, status, code):
    response = upload(api, content)
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert count_datasets(api) == 0


def test_csv_error_payload_has_total_and_details(api):
    response = upload(api, CSV.replace(b"2.5", b"-1"))
    assert response.json()["error"]["total_errors"] == 1
    assert response.json()["error"]["details"] == [{"row": 2, "column": "sale_qty", "code": "invalid_quantity"}]


def test_postgresql_rejects_large_incompressible_index_key(api):
    # Reproduce the physical failure without relying on PostgreSQL's text compression.
    code = "".join(hashlib.sha256(str(i).encode()).hexdigest() for i in range(160))
    with pytest.raises(DBAPIError) as error:
        with api.engine.begin() as connection:
            connection.execute(insert(Product).values(store_id=api.store, external_code=code))
    assert error.value.orig.sqlstate == "54000"
    with api.engine.connect() as connection:
        assert connection.execute(select(func.count()).select_from(Product).where(Product.store_id == api.store)).scalar_one() == 0


@pytest.mark.parametrize("code", ["a" * 1025, "ắ" * 342,
    "".join(hashlib.sha256(str(i).encode()).hexdigest() for i in range(160))])
def test_long_product_code_is_422_before_any_database_write(api, code):
    statements = []

    def capture(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement.lstrip().split()[0].upper())

    event.listen(api.engine, "before_cursor_execute", capture)
    try:
        response = upload(api, CSV.replace(b"001", code.encode("utf-8")))
    finally:
        event.remove(api.engine, "before_cursor_execute", capture)
    assert response.status_code == 422
    assert response.json()["error"] == {"code": "csv_invalid", "message": "Tệp có 1 lỗi cần sửa.",
        "details": [{"row": 2, "column": "product_code", "code": "product_code_too_long"}], "total_errors": 1}
    assert not {"INSERT", "UPDATE", "DELETE"}.intersection(statements)
    assert count_datasets(api) == 0
    assert upload(api).status_code == 202


@pytest.mark.parametrize("code", ["".join(hashlib.sha256(str(i).encode()).hexdigest() for i in range(16)),
                                   "ắ" * 341 + "a", "🍎" * 256])
def test_product_code_at_utf8_limit_is_stored_after_trim(api, code):
    response = upload(api, CSV.replace(b"001", (" \t" + code + " ").encode("utf-8")))
    assert response.status_code == 202
    with api.engine.connect() as connection:
        assert connection.execute(select(Product.external_code).where(Product.store_id == api.store)).scalar_one() == code


def test_product_unit_conflict_preserves_published_snapshot(api):
    old = api.seed()
    response = upload(api, CSV.replace(b",kg,", b",g,"))
    assert response.status_code == 409
    assert response.json()["error"]["total_conflicts"] == 1
    assert response.json()["error"]["details"] == [{"product_code": "001", "existing_unit": "kg", "incoming_unit": "g"}]
    assert api.client.get("/api/v1/datasets/active").json()["run"]["run_id"] == old.run
    assert count_datasets(api) == 1


def test_multipart_shape_extension_and_body_limit(api, monkeypatch):
    assert upload(api, filename="sales.txt").status_code == 400
    assert api.client.post("/api/v1/datasets", content=CSV).status_code == 400
    assert api.client.post("/api/v1/datasets", files=[("file", ("a.csv", CSV)), ("file", ("b.csv", CSV))]).status_code == 400
    assert api.client.post("/api/v1/datasets", files={"wrong": ("a.csv", CSV)}).status_code == 400
    assert api.client.post("/api/v1/datasets", files={"file": ("a.csv", CSV)}, data={"extra": "x"}).status_code == 400
    monkeypatch.setattr(datasets_router, "MAX_UPLOAD_BODY_BYTES", 8)
    response = upload(api)
    assert response.status_code == 413 and response.json()["error"]["code"] == "file_rejected"
    assert count_datasets(api) == 0


@pytest.mark.parametrize("status, expected", [("queued", "run_not_ready"), ("running", "run_not_ready"), ("failed", "run_failed")])
def test_unpublished_runs_never_become_active_results(api, status, expected):
    api.seed(status=status, active=False)
    for path in ("/api/v1/datasets/active", "/api/v1/products", "/api/v1/recommendations"):
        response = api.client.get(path)
        assert response.status_code == 409 and response.json()["error"]["code"] == expected


def test_empty_store_returns_not_found(api):
    for path in ("/api/v1/datasets/active", "/api/v1/datasets/9223372036854775807", "/api/v1/products",
                 "/api/v1/recommendations"):
        response = api.client.get(path)
        assert response.status_code == 404 and response.json()["error"]["code"] == "not_found"


def test_active_uses_published_run_while_status_returns_latest_attempt(api):
    old = api.seed()
    with api.engine.begin() as connection:
        latest = connection.execute(insert(PipelineRun).values(dataset_id=old.dataset, status="failed", error_code="pipeline_failed")
                                    .returning(PipelineRun.id)).scalar_one()
    assert api.client.get("/api/v1/datasets/active").json()["run"]["run_id"] == old.run
    response = api.client.get(f"/api/v1/datasets/{old.dataset}").json()
    assert response["run"]["run_id"] == latest and response["run"]["error"] == "pipeline_failed"


def test_products_and_demand_keep_source_values_and_missing_recovery(api):
    old = api.seed()
    response = api.client.get("/api/v1/products")
    assert response.status_code == 200, response.text
    item = response.json()["products"][0]
    assert item == {"product_id": old.product, "product_code": "001", "name": "Old", "unit": "kg",
                    "observed_days": 2, "date_min": "2026-11-01", "date_max": "2026-11-02",
                    "result_status": "unavailable", "warnings": ["insufficient_forecast_data"]}
    response = api.client.get(f"/api/v1/products/{old.product}/demand")
    assert response.status_code == 200
    assert response.json()["days"][0] == {"date": "2026-11-01", "observed_qty": 2.5, "recovered_qty": None,
                                          "stockout_hours": None, "is_censored": None, "method": None}
    with api.engine.begin() as connection:
        connection.execute(insert(RecoveredDemand).values(dataset_id=old.dataset, product_id=old.product, run_id=old.run,
            sales_date=date(2026, 11, 1), recovered_qty=3, is_censored=True, method="fixture_only"))
    response = api.client.get(f"/api/v1/products/{old.product}/demand").json()
    assert response["days"][0]["recovered_qty"] == 3 and response["days"][0]["is_censored"] is True


def test_stockout_rates_exclude_unknown_and_use_store_calendar(api):
    old = api.seed()
    with api.engine.begin() as connection:
        connection.execute(insert(SalesHourly), [
            {"dataset_id": old.dataset, "product_id": old.product, "sales_date": date(2026, 11, 1), "hour": 6, "is_stockout": True},
            {"dataset_id": old.dataset, "product_id": old.product, "sales_date": date(2026, 11, 2), "hour": 6, "is_stockout": False},
            {"dataset_id": old.dataset, "product_id": old.product, "sales_date": date(2026, 11, 2), "hour": 7, "is_stockout": None},
        ])
    response = api.client.get(f"/api/v1/products/{old.product}/stockouts")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["timezone"] == "Asia/Ho_Chi_Minh"
    assert data["by_hour"][6] == {"hour": 6, "known_count": 2, "stockout_count": 1, "unknown_count": 0, "stockout_rate": .5}
    assert data["by_hour"][7]["known_count"] == 0 and data["by_hour"][7]["stockout_rate"] is None
    assert data["by_hour"][7]["unknown_count"] == 2
    assert data["by_weekday"][6]["stockout_rate"] == 1  # 2026-11-01 is Sunday.
    assert data["by_weekday"][6]["unknown_count"] == 23
    assert data["by_weekday"][0]["stockout_rate"] == 0


def test_cost_get_put_rounding_and_upsert_do_not_create_runs(api):
    old = api.seed()
    path = f"/api/v1/products/{old.product}/costs"
    assert api.client.get(path).json()["costs"] is None
    response = api.client.put(path, json={"c_d": 2.12345, "c_t": 6})
    assert response.status_code == 200, response.text
    assert response.json()["costs"] == {"c_d": 2.1235, "c_t": 6}
    assert response.json()["updated_at"] is not None
    assert api.client.put(path, json={"c_d": 3, "c_t": 9}).status_code == 200
    assert api.client.get(path).json()["costs"] == {"c_d": 3, "c_t": 9}
    with api.engine.connect() as connection:
        assert connection.execute(select(func.count()).select_from(CostSetting).where(CostSetting.product_id == old.product)).scalar_one() == 1
        assert connection.execute(select(func.count()).select_from(PipelineRun).where(PipelineRun.dataset_id == old.dataset)).scalar_one() == 1


@pytest.mark.parametrize("body", [
    '{"c_d":0,"c_t":1}', '{"c_d":-1,"c_t":1}', '{"c_d":NaN,"c_t":1}',
    '{"c_d":Infinity,"c_t":1}', '{"c_d":true,"c_t":1}', '{"c_d":"2","c_t":1}',
    '{"c_d":null,"c_t":1}', '{"c_d":2}', '{"c_d":2,"c_t":1,"extra":3}',
    '{"c_d":0.00001,"c_t":1}', '{"c_d":10000000000000000,"c_t":1}', '{',
])
def test_invalid_costs_have_consistent_error_and_no_write(api, body):
    old = api.seed()
    response = api.client.put(f"/api/v1/products/{old.product}/costs", content=body, headers={"content-type": "application/json"})
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "cost_invalid"
    assert api.client.get(f"/api/v1/products/{old.product}/costs").json()["costs"] is None


def test_cross_store_resources_and_absent_product_are_not_exposed(api):
    foreign = api.seed(store_id=api.other)
    api.seed()
    assert api.client.get(f"/api/v1/datasets/{foreign.dataset}").status_code == 404
    for product in (foreign.product, 9223372036854775807):
        for suffix in ("demand", "stockouts", "costs"):
            assert api.client.get(f"/api/v1/products/{product}/{suffix}").status_code == 404
        assert api.client.put(f"/api/v1/products/{product}/costs", json={"c_d": 1, "c_t": 2}).status_code == 404


def test_import_budget_expiring_after_writes_rolls_back(api, monkeypatch):
    clock = {"now": 100.0}
    monkeypatch.setattr(import_budget, "monotonic", lambda: clock["now"])
    original = csv_import._write_snapshot

    def expire_after_writes(*args):
        result = original(*args)
        clock["now"] = 221.0
        return result

    monkeypatch.setattr(csv_import, "_write_snapshot", expire_after_writes)
    response = upload(api)
    assert response.status_code == 408 and response.json()["error"]["code"] == "import_timeout"
    assert count_datasets(api) == 0


def test_store_lock_wait_is_limited_by_import_budget(api):
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None, store_id=api.store, import_timeout_seconds=.25)
    with api.engine.connect() as blocker:
        transaction = blocker.begin()
        blocker.execute(select(Store.id).where(Store.id == api.store).with_for_update())
        try:
            response = upload(api)
        finally:
            transaction.rollback()
    assert response.status_code == 408, response.text
    assert count_datasets(api) == 0


def test_internal_errors_do_not_expose_sql_parameters(api):
    def fail(connection, cursor, statement, parameters, context, executemany):
        if statement.startswith("INSERT INTO dataset "):
            raise RuntimeError("sensitive query and parameter values")

    event.listen(api.engine, "before_cursor_execute", fail)
    try:
        response = upload(api)
    finally:
        event.remove(api.engine, "before_cursor_execute", fail)
    assert response.status_code == 500 and response.json()["error"]["code"] == "internal_error"
    assert "sensitive" not in response.text and count_datasets(api) == 0


def test_openapi_matches_scope_and_error_schemas():
    schema = TestClient(app).get("/openapi.json").json()
    paths = schema["paths"]
    assert "/api/v1/products/{product_id}/recommendation" in paths
    assert "/api/v1/recommendations" in paths
    assert "/api/v1/products/{product_id}/scenarios" not in paths
    assert "/api/v1/datasets/{dataset_id}/runs" in paths
    upload_schema = paths["/api/v1/datasets"]["post"]
    assert "multipart/form-data" in upload_schema["requestBody"]["content"]
    assert upload_schema["responses"]["202"]["content"]["application/json"]["schema"]["$ref"].endswith("DatasetAccepted")
    assert upload_schema["responses"]["422"]["content"]["application/json"]["schema"]["$ref"].endswith("ErrorResponse")


def test_store_configuration_is_required_without_automatic_seed():
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    try:
        response = TestClient(app).get("/api/v1/products")
        assert response.status_code == 503 and response.json()["error"]["code"] == "store_not_configured"
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("endpoint", ["products", "demand", "active"])
def test_response_keeps_original_pair_during_concurrent_publication(api, endpoint):
    old = api.seed()
    new = api.seed(active=False, name="New snapshot")
    with api.engine.begin() as connection:
        for context, quantity in ((old, 3), (new, 9)):
            connection.execute(insert(RecoveredDemand).values(dataset_id=context.dataset, product_id=context.product,
                run_id=context.run, sales_date=date(2026, 11, 1), recovered_qty=quantity,
                is_censored=True, method="fixture_only"))
    switched = []

    def publish_after_selection(connection, cursor, statement, parameters, context, executemany):
        if not switched and "dataset.id AS dataset_id" in statement and "pipeline_run.status" in statement:
            switched.append(True)
            with api.engine.begin() as writer:
                writer.execute(update(Dataset).where(Dataset.id == old.dataset).values(is_active=False))
                writer.execute(update(Dataset).where(Dataset.id == new.dataset).values(is_active=True, active_run_id=new.run))

    paths = {"products": "/api/v1/products", "demand": f"/api/v1/products/{old.product}/demand",
             "active": "/api/v1/datasets/active"}
    event.listen(api.engine, "after_cursor_execute", publish_after_selection)
    try:
        response = api.client.get(paths[endpoint])
    finally:
        event.remove(api.engine, "after_cursor_execute", publish_after_selection)
    assert response.status_code == 200, response.text
    assert switched and response.json()["dataset_id"] == old.dataset
    if endpoint == "active":
        assert response.json()["run"]["run_id"] == old.run
        assert response.json()["active_run_id"] == old.run
    else:
        assert response.json()["run_id"] == old.run
        if endpoint == "products":
            assert response.json()["products"][0]["name"] == "Old"
        else:
            assert response.json()["days"][0]["recovered_qty"] == 3


def test_daily_only_stockouts_keep_all_hours_unknown(api):
    old = api.seed()
    response = api.client.get(f"/api/v1/products/{old.product}/stockouts").json()
    assert all(item["known_count"] == 0 and item["unknown_count"] == 2 and item["stockout_rate"] is None
               for item in response["by_hour"])


@pytest.mark.parametrize("name, timezone", [("  ", "Asia/Ho_Chi_Minh"), ("Shop", "Not/A_Timezone")])
def test_store_initialization_rejects_bad_input_before_database_access(name, timezone):
    with pytest.raises(ValueError):
        create_store(None, name=name, timezone=timezone)


@pytest.mark.parametrize("path", ["/api/v1/datasets/0", "/api/v1/products/-1/demand", "/api/v1/datasets/9223372036854775808"])
def test_invalid_resource_id_uses_error_envelope(api, path):
    response = api.client.get(path)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "request_invalid"


def test_missing_configured_store_does_not_create_one(api):
    app.dependency_overrides[get_store_id] = lambda: 9223372036854775807
    assert upload(api).status_code == 404
    assert api.client.get("/api/v1/products").status_code == 404
    assert count_datasets(api) == 0


def test_malformed_multipart_and_missing_file_do_not_write(api):
    response = api.client.post("/api/v1/datasets", content=b"broken", headers={"content-type": "multipart/form-data"})
    assert response.status_code == 400 and response.json()["error"]["code"] == "file_rejected"
    response = api.client.post("/api/v1/datasets", content=b"--boundary--\r\n",
                               headers={"content-type": "multipart/form-data; boundary=boundary"})
    assert response.status_code == 400
    assert count_datasets(api) == 0


def test_slow_upload_body_times_out_before_import():
    class SlowRequest:
        headers = {"content-type": "multipart/form-data; boundary=boundary"}

        async def stream(self):
            await asyncio.sleep(10)
            yield b"not reached"

    with pytest.raises(ImportTimedOut):
        asyncio.run(datasets_router.upload(SlowRequest(), None, None, 1, None,
                    Settings(_env_file=None, import_timeout_seconds=.01)))


def _serve_forecast(api, seeded, *, status, method, levels=(0.25, 0.5, 0.75), values=(2, 4, 8)):
    with api.engine.begin() as connection:
        connection.execute(update(RunProduct).where(RunProduct.run_id == seeded.run, RunProduct.product_id == seeded.product)
                           .values(result_status=status, warnings=[]))
        connection.execute(insert(ForecastQuantile), [
            {"run_id": seeded.run, "dataset_id": seeded.dataset, "product_id": seeded.product,
             "target_date": date(2026, 11, 3), "forecast_origin_date": date(2026, 11, 2), "kind": "tomorrow",
             "method": method, "quantile_level": Decimal(str(level)), "value": Decimal(str(value))}
            for level, value in zip(levels, values)])


def _save_costs(api, product, c_d, c_t):
    with api.engine.begin() as connection:
        connection.execute(insert(CostSetting).values(product_id=product, cost_over=Decimal(str(c_d)), cost_under=Decimal(str(c_t))))


@pytest.mark.parametrize("status, method", [("available", "lightgbm_quantile"), ("fallback", "fallback_baseline")])
@pytest.mark.parametrize("costs", [None, (1, 3), (1, 1000), (0.1234, 2.5)])
def test_store_recommendations_equal_the_product_endpoint_in_every_branch(api, status, method, costs):
    seeded = api.seed()
    _serve_forecast(api, seeded, status=status, method=method)
    if costs:
        _save_costs(api, seeded.product, *costs)
    body = api.client.get("/api/v1/recommendations").json()
    single = api.client.get(f"/api/v1/products/{seeded.product}/recommendation").json()
    (item,) = body["items"]
    for field in ("unit", "costs", "alpha", "recommended_qty", "method", "result_status", "warnings"):
        assert item[field] == single[field], field
    assert body["target_date"] == single["target_date"] == "2026-11-03"
    assert (item["costs"] is None) == (costs is None) and (item["recommended_qty"] is None) == (costs is None)
    if costs == (1, 1000):
        assert "alpha_clamped" in item["warnings"]


def test_store_recommendations_use_only_the_serving_snapshot_of_this_store(api):
    old = api.seed(code="OLD", active=False)
    api.seed(store_id=api.other, code="999", name="Other store")
    mine = api.seed(code="001", name="Mine")
    _save_costs(api, old.product, 2, 6)  # a cost row outside the serving dataset must not leak
    _save_costs(api, mine.product, 2, 6)
    body = api.client.get("/api/v1/recommendations").json()
    assert [item["product_code"] for item in body["items"]] == ["001"]
    (item,) = body["items"]
    assert item["name"] == "Mine" and item["costs"] == {"c_d": 2.0, "c_t": 6.0}
    # Costs exist but the forecast does not: no quantity is invented.
    assert item["result_status"] == "unavailable" and item["recommended_qty"] is None and item["alpha"] is None
    assert (body["dataset_id"], body["run_id"]) == (mine.dataset, mine.run)


@pytest.mark.parametrize("damage", ["unavailable_with_quantiles", "available_without_quantiles", "missing_run_product"])
def test_store_recommendations_reject_incomplete_published_results(api, damage):
    seeded = api.seed()
    with api.engine.begin() as connection:
        if damage == "unavailable_with_quantiles":
            connection.execute(insert(ForecastQuantile).values(
                run_id=seeded.run, dataset_id=seeded.dataset, product_id=seeded.product, target_date=date(2026, 11, 3),
                forecast_origin_date=date(2026, 11, 2), kind="tomorrow", method="lightgbm_quantile",
                quantile_level=Decimal("0.5"), value=Decimal("3")))
        elif damage == "available_without_quantiles":
            connection.execute(update(RunProduct).where(RunProduct.run_id == seeded.run).values(result_status="available", warnings=[]))
        else:
            connection.execute(delete(RunProduct).where(RunProduct.run_id == seeded.run))
    response = api.client.get("/api/v1/recommendations")
    assert response.status_code == 500 and response.json()["error"]["code"] == "internal_error"
