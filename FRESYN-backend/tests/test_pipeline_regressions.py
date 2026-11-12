import io
import threading
from decimal import Decimal

import pandas as pd
import pytest
from sqlalchemy import delete, func, insert, select, text, update

from app.dependencies import get_runtime
from app.main import api as app
from app.models import Dataset, PipelineRun, RecoveredDemand, RunProduct, SalesHourly
from app.services import csv_import, pipeline
from app.services.errors import OwnershipLost
from app.services.pipeline_runtime import PipelineRuntime
from test_core_api import api, upload
from test_pipeline_integration import accept, sample, state


@pytest.mark.parametrize("quantity", ["10000000000.000001", "100000000000.000001", "99999999999999.999999"])
def test_in_stock_recovery_preserves_exact_stored_quantity(api, quantity):
    row = {"product_code": "001", "date": "2026-11-01", "sale_qty": quantity, "quantity_unit": "kg"}
    row.update({f"hour_stockout_{hour:02d}": "0" for hour in range(24)})
    accepted = accept(api, pd.DataFrame([row]).to_csv(index=False).encode())
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    assert state(api, accepted.run_id)["status"] == "succeeded"
    with api.engine.connect() as connection:
        recovered = connection.execute(select(RecoveredDemand.recovered_qty)
            .where(RecoveredDemand.run_id == accepted.run_id)).scalar_one()
    assert recovered == Decimal(quantity)


def test_large_preview_costs_keep_alpha_and_quantity(api):
    accepted = accept(api, sample())
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    product = next(p for p in api.client.get("/api/v1/products").json()["products"]
                   if p["result_status"] != "unavailable")
    path = f'/api/v1/products/{product["product_id"]}/recommendation'
    base = api.client.get(path, params={"c_d": 1, "c_t": 1}).json()
    response = api.client.get(path, params={"c_d": "1e308", "c_t": "1e308"})
    assert response.status_code == 200
    assert response.json()["alpha"] == base["alpha"] == .5
    assert response.json()["recommended_qty"] == base["recommended_qty"]
    assert api.client.get(path).json()["costs"] is None


@pytest.mark.parametrize("loss", ["disconnect", "invalidate", "unlock"])
def test_lost_owner_rejects_requests_without_reacquiring_or_writing(api, monkeypatch, loss):
    runtime = PipelineRuntime(api.engine, api.store).start()
    app.dependency_overrides.pop(get_runtime)
    monkeypatch.setattr(app.state, "pipeline_runtime", runtime)
    try:
        if loss == "disconnect":
            runtime.owner.connection.driver_connection.close()
        elif loss == "invalidate":
            runtime.owner.invalidate()
        else:
            runtime.owner.execute(text("SELECT pg_advisory_unlock(:key)"), {"key": -api.store})
            runtime.owner.commit()
        assert upload(api).status_code == 503
        with pytest.raises(OwnershipLost):
            runtime.ensure_owner()
        with api.engine.connect() as connection:
            assert connection.execute(select(func.count()).select_from(PipelineRun)).scalar_one() == 0
        # A replacement may own the store, but the old runtime stays unavailable.
        replacement = PipelineRuntime(api.engine, api.store).start()
        try:
            assert upload(api).status_code == 503
            replacement.ensure_owner()
        finally:
            replacement.close()
    finally:
        runtime.close()


@pytest.mark.parametrize("takeover_first", [False, True])
def test_running_ml_stops_at_checkpoint_after_owner_loss(api, monkeypatch, takeover_first):
    runtime = PipelineRuntime(api.engine, api.store).start()
    replacement = None
    entered, release = threading.Event(), threading.Event()
    original = pipeline.run_pipeline

    def slow(*args, **kwargs):
        entered.set()
        assert release.wait(10)
        return original(*args, **kwargs)

    monkeypatch.setattr(pipeline, "run_pipeline", slow)
    try:
        accepted = accept(api)
        future = runtime.submit(accepted.run_id)
        assert entered.wait(5)
        runtime.owner.connection.driver_connection.close()
        if takeover_first:
            replacement = PipelineRuntime(api.engine, api.store).start()
        release.set()
        future.result(timeout=10)
        if replacement is None:
            assert state(api, accepted.run_id)["status"] == "running"  # Recovery belongs to the next owner.
            replacement = PipelineRuntime(api.engine, api.store).start()
        assert state(api, accepted.run_id)["error_code"] == "process_interrupted"
        new = pipeline.retry(api.engine, api.store, accepted.dataset_id)
        assert runtime.submit(new["run_id"]) is None
        assert state(api, new["run_id"])["status"] == "queued"
        replacement.submit(new["run_id"]).result(timeout=10)
        assert state(api, new["run_id"])["status"] == "succeeded"
    finally:
        release.set()
        runtime.close()
        if replacement is not None:
            replacement.close()


@pytest.mark.parametrize("stage", ["validation", "after_insert"])
def test_owner_loss_during_import_rolls_back_before_acceptance(api, monkeypatch, stage):
    runtime = PipelineRuntime(api.engine, api.store).start()
    app.dependency_overrides[get_runtime] = lambda: runtime
    name = "validate_and_adapt" if stage == "validation" else "_write_snapshot"
    original = getattr(csv_import, name)

    def lose_owner(*args, **kwargs):
        result = original(*args, **kwargs)
        runtime.owner.connection.driver_connection.close()
        return result

    monkeypatch.setattr(csv_import, name, lose_owner)
    try:
        response = upload(api)
        assert response.status_code == 503 and response.json()["error"]["code"] == "pipeline_unavailable"
        with api.engine.connect() as connection:
            assert connection.execute(select(func.count()).select_from(Dataset)).scalar_one() == 0
    finally:
        runtime.close()


def test_owner_loss_just_before_publication_keeps_previous_active(api, monkeypatch):
    old = api.seed()
    runtime = PipelineRuntime(api.engine, api.store).start()
    original = pipeline.publish

    def lose_then_publish(*args, **kwargs):
        runtime.owner.connection.driver_connection.close()
        return original(*args, **kwargs)

    monkeypatch.setattr(pipeline, "publish", lose_then_publish)
    try:
        accepted = accept(api)
        runtime.submit(accepted.run_id).result(timeout=10)
        assert state(api, accepted.run_id)["status"] == "running"
        assert api.client.get("/api/v1/datasets/active").json()["active_run_id"] == old.run
        with api.engine.connect() as connection:
            assert connection.execute(select(func.count()).select_from(RunProduct)
                .where(RunProduct.run_id == accepted.run_id)).scalar_one() == 0
    finally:
        runtime.close()


def test_owner_loss_during_retry_rolls_back_new_run(api, monkeypatch):
    old = api.seed()
    runtime = PipelineRuntime(api.engine, api.store).start()
    app.dependency_overrides[get_runtime] = lambda: runtime
    original = pipeline._check_units

    def lose_owner(*args, **kwargs):
        original(*args, **kwargs)
        runtime.owner.connection.driver_connection.close()

    monkeypatch.setattr(pipeline, "_check_units", lose_owner)
    try:
        response = api.client.post(f"/api/v1/datasets/{old.dataset}/runs")
        assert response.status_code == 503
        with api.engine.connect() as connection:
            assert connection.execute(select(func.count()).select_from(PipelineRun)).scalar_one() == 1
        assert api.client.get("/api/v1/datasets/active").json()["active_run_id"] == old.run
    finally:
        runtime.close()


def test_sample_demand_stockout_totals_match_all_known_source_flags(api):
    content = sample()
    accepted = accept(api, content)
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    frame = pd.read_csv(io.BytesIO(content), dtype=str, keep_default_na=False)
    for product in api.client.get("/api/v1/products").json()["products"]:
        expected = {row["date"]: sum(int(row[f"hour_stockout_{hour:02d}"]) for hour in range(6, 22))
                    for row in frame[frame["product_code"] == product["product_code"]].to_dict("records")}
        days = api.client.get(f'/api/v1/products/{product["product_id"]}/demand').json()["days"]
        assert {row["date"]: row["stockout_hours"] for row in days} == expected


@pytest.mark.parametrize("signal, expected", [("positive", 1), ("zero", 0), ("unknown", None),
                                             ("missing", None), ("no_window", None), ("different_window", 0)])
def test_demand_stockout_total_uses_published_run_window(api, signal, expected):
    old = api.seed()
    with api.engine.begin() as connection:
        window = [7, 21] if signal == "different_window" else [6, 21]
        metadata = {} if signal == "no_window" else {"config": {"selling_hours": window}}
        connection.execute(update(PipelineRun).where(PipelineRun.id == old.run).values(run_metadata=metadata))
        connection.execute(insert(SalesHourly), [{"dataset_id": old.dataset, "product_id": old.product,
            "sales_date": "2026-11-01", "hour": hour, "is_stockout": hour in (0, 6) and signal != "zero"}
            for hour in range(24)])
        query = (SalesHourly.dataset_id == old.dataset) & (SalesHourly.hour == 10)
        if signal == "unknown":
            connection.execute(update(SalesHourly).where(query).values(is_stockout=None))
        elif signal == "missing":
            connection.execute(delete(SalesHourly).where(query))
        # A newer attempt with another window must not change the published response.
        connection.execute(insert(PipelineRun).values(dataset_id=old.dataset, status="failed",
            run_metadata={"config": {"selling_hours": [0, 23]}}))
    result = api.client.get(f"/api/v1/products/{old.product}/demand").json()
    assert result["run_id"] == old.run
    assert result["days"][0]["stockout_hours"] == expected
    assert result["days"][1]["stockout_hours"] is None
