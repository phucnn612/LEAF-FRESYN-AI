import io
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import event, func, select, update

from fresyn_ml.pipeline import PipelineOutputError, load_pipeline_config, run_pipeline

from app.dependencies import get_runtime, get_store_id
from app.main import api as app
from app.models import Dataset, ForecastQuantile, PipelineRun, RecoveredDemand, RunProduct
from app.services import pipeline
from app.services.csv_import import RunInProgress, import_csv
from app.services.pipeline_runtime import PipelineRuntime
from test_core_api import CSV, api, upload


def accept(api, content=CSV):
    return import_csv(api.engine, io.BytesIO(content), store_id=api.store, file_name="test.csv")


def state(api, run_id):
    with api.engine.connect() as connection:
        return connection.execute(select(PipelineRun.__table__).where(PipelineRun.id == run_id)).mappings().one()


def prepare(api, content=CSV):
    accepted = accept(api, content)
    assert pipeline.claim(api.engine, api.store, accepted.run_id) == accepted.dataset_id
    config = load_pipeline_config()
    daily, hourly, ids = pipeline.load_input(api.engine, accepted.dataset_id, config)
    result = run_pipeline(daily, hourly, config=config, primary=None)
    return accepted, config, daily, ids, result


def sample():
    return (Path(__file__).resolve().parents[2] / "FRESYN-ml/tests/fixtures/freshretailnet_train_sample.csv").read_bytes()


def test_real_pipeline_publishes_and_cost_change_only_calls_c(api, monkeypatch):
    accepted = accept(api, sample())
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    run = state(api, accepted.run_id)
    assert run["status"] == "succeeded" and run["finished_at"] is not None
    assert run["metadata"]["quantile_levels"] == list(load_pipeline_config().quantile_levels)
    assert run["config_hash"] and run["code_version"] == "fresyn-ml/0.1.0"
    products = api.client.get("/api/v1/products").json()
    assert products["run_id"] == accepted.run_id
    available = [p for p in products["products"] if p["result_status"] != "unavailable"]
    assert available
    product_id = available[0]["product_id"]
    path = f"/api/v1/products/{product_id}/recommendation"
    assert api.client.get(path).json()["recommended_qty"] is None

    def forbidden(*args, **kwargs):
        raise AssertionError("Changing costs must not execute A/B")

    monkeypatch.setattr(pipeline, "run_pipeline", forbidden)
    assert api.client.put(f"/api/v1/products/{product_id}/costs", json={"c_d": 1, "c_t": 3}).status_code == 200
    stored = api.client.get(path).json()
    preview = api.client.get(path, params={"c_d": 3, "c_t": 1}).json()
    assert stored["alpha"] == .75 and preview["alpha"] == .25
    assert stored["recommended_qty"] >= preview["recommended_qty"]
    assert api.client.get(path).json() == stored
    assert stored["run_id"] == preview["run_id"] == accepted.run_id
    assert api.client.get(f"/api/v1/products/{product_id}/demand").json()["days"]


def test_all_unavailable_is_a_success_without_fake_forecasts(api):
    accepted = accept(api)
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    assert state(api, accepted.run_id)["status"] == "succeeded"
    products = api.client.get("/api/v1/products").json()["products"]
    assert len(products) == 1 and products[0]["result_status"] == "unavailable"
    result = api.client.get(f'/api/v1/products/{products[0]["product_id"]}/recommendation',
                            params={"c_d": 1, "c_t": 3}).json()
    assert result["recommended_qty"] is None and result["alpha"] is None
    assert result["quantiles"] == [] and result["method"] is None and result["warnings"]


def test_lightgbm_primary_reaches_postgresql_and_recommendation(api):
    rows = []
    for product in range(4):
        for day in pd.date_range("2026-01-01", periods=100):
            row = {"product_code": f"00{product}", "date": day.date().isoformat(),
                   "sale_qty": 10 + product + day.day_of_week, "quantity_unit": "normalized"}
            row.update({f"hour_stockout_{hour:02d}": "0" for hour in range(24)})
            rows.append(row)
    accepted = accept(api, pd.DataFrame(rows).to_csv(index=False).encode())
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    assert state(api, accepted.run_id)["status"] == "succeeded"
    products = api.client.get("/api/v1/products").json()["products"]
    assert {product["result_status"] for product in products} == {"available"}
    response = api.client.get(f'/api/v1/products/{products[0]["product_id"]}/recommendation', params={"c_d": 1, "c_t": 3})
    assert response.status_code == 200, response.text
    assert response.json()["method"] == "lightgbm_quantile"
    assert len(response.json()["quantiles"]) == 10 and response.json()["recommended_qty"] >= 0


@pytest.mark.parametrize("change", ["missing_product", "missing_recovered", "wrong_recovered_day",
                                  "negative", "infinite", "bad_flag", "bad_metadata", "wrong_grid"])
def test_invalid_output_is_never_published(api, change):
    accepted, config, daily, ids, result = prepare(api)
    if change == "missing_product":
        result.products = result.products.iloc[0:0]
    elif change == "missing_recovered":
        result.recovered = result.recovered.iloc[0:0]
    elif change == "wrong_recovered_day":
        result.recovered.loc[0, "date"] = pd.Timestamp("2026-10-01")
    elif change in ("negative", "infinite"):
        result.recovered.loc[0, "recovered_qty"] = -1 if change == "negative" else float("inf")
    elif change == "bad_flag":
        result.recovered["is_censored"] = ["unknown"]
    elif change == "bad_metadata":
        result.metadata = {}
    else:
        result.metadata["quantile_levels"] = [.5]
    with pytest.raises((PipelineOutputError, ValueError, TypeError)):
        pipeline.publish(api.engine, api.store, accepted.dataset_id, accepted.run_id, result, daily, config, ids)
    assert api.client.get("/api/v1/datasets/active").status_code == 409
    with api.engine.connect() as connection:
        assert connection.execute(select(func.count()).select_from(RunProduct)
            .where(RunProduct.run_id == accepted.run_id)).scalar_one() == 0


@pytest.mark.parametrize("change", ["missing_level", "crossing", "unknown_product", "wrong_origin",
                                  "wrong_target", "duplicate", "overflow", "metadata_nan"])
def test_quantile_storage_boundary_rejects_invalid_forecasts(api, change):
    accepted, config, daily, ids, result = prepare(api, sample())
    assert not result.quantiles.empty
    if change == "missing_level":
        result.quantiles = result.quantiles.drop(result.quantiles.index[0])
    elif change == "crossing":
        result.quantiles.loc[0, "value"] = 100000
    elif change == "unknown_product":
        result.quantiles.loc[0, "product_code"] = "unknown"
    elif change == "wrong_origin":
        result.quantiles.loc[0, "forecast_origin_date"] -= pd.Timedelta(days=1)
    elif change == "wrong_target":
        idx = result.quantiles.index[result.quantiles["kind"] == "tomorrow"][0]
        result.quantiles.loc[idx, "target_date"] += pd.Timedelta(days=1)
    elif change == "duplicate":
        result.quantiles = pd.concat([result.quantiles, result.quantiles.iloc[:1]], ignore_index=True)
    elif change == "overflow":
        result.quantiles["value"] = 1e14
    else:
        result.metadata["invalid"] = float("nan")
    with pytest.raises((PipelineOutputError, ValueError)):
        pipeline.publish(api.engine, api.store, accepted.dataset_id, accepted.run_id, result, daily, config, ids)
    with api.engine.connect() as connection:
        assert connection.execute(select(func.count()).select_from(ForecastQuantile)
            .where(ForecastQuantile.run_id == accepted.run_id)).scalar_one() == 0


@pytest.mark.parametrize("point", ["results", "success", "deactivate", "activate"])
def test_publication_failure_rolls_back_and_keeps_previous_snapshot(api, monkeypatch, point):
    old = api.seed()
    accepted = accept(api)
    original = pipeline.run_pipeline

    def run(*args, **kwargs):
        return original(*args, **kwargs)

    monkeypatch.setattr(pipeline, "run_pipeline", run)
    hit = []

    def inject(connection, cursor, statement, parameters, context, executemany):
        match = ((point == "results" and statement.startswith("INSERT INTO recovered_demand"))
                 or (point == "success" and statement.startswith("UPDATE pipeline_run") and "config_hash" in statement)
                 or (point == "deactivate" and statement.startswith("UPDATE dataset") and "dataset.id !=" in statement)
                 or (point == "activate" and statement.startswith("UPDATE dataset") and "active_run_id" in statement))
        if match and not hit:
            hit.append(True)
            raise RuntimeError("injected publication failure with private data")

    event.listen(api.engine, "after_cursor_execute", inject)
    try:
        pipeline.execute_run(api.engine, api.store, accepted.run_id)
    finally:
        event.remove(api.engine, "after_cursor_execute", inject)
    assert hit and state(api, accepted.run_id)["status"] == "failed"
    assert api.client.get("/api/v1/datasets/active").json()["active_run_id"] == old.run
    assert "private" not in api.client.get(f"/api/v1/datasets/{accepted.dataset_id}").text
    with api.engine.connect() as connection:
        for model in (RunProduct, RecoveredDemand, ForecastQuantile):
            assert connection.execute(select(func.count()).select_from(model)
                .where(model.run_id == accepted.run_id)).scalar_one() == 0


def test_claim_once_progress_and_late_result_cannot_publish(api):
    accepted, config, daily, ids, result = prepare(api)
    assert pipeline.claim(api.engine, api.store, accepted.run_id) is None
    pipeline.progress(api.engine, api.store, accepted.run_id, "forecast")
    assert state(api, accepted.run_id)["step"] == "forecast"
    pipeline.fail(api.engine, api.store, accepted.run_id, "process_interrupted")
    assert pipeline.publish(api.engine, api.store, accepted.dataset_id, accepted.run_id,
                            result, daily, config, ids) is False
    assert state(api, accepted.run_id)["error_code"] == "process_interrupted"
    assert pipeline.claim(api.engine, api.store, accepted.run_id) is None


def test_retry_preserves_history_and_get_run_uses_exact_id(api):
    accepted = accept(api)
    assert api.client.post(f"/api/v1/datasets/{accepted.dataset_id}/runs").status_code == 409
    pipeline.fail(api.engine, api.store, accepted.run_id, "pipeline_failed")
    response = api.client.post(f"/api/v1/datasets/{accepted.dataset_id}/runs")
    assert response.status_code == 202
    new = response.json()
    assert new["run_id"] != accepted.run_id
    old = api.client.get(f"/api/v1/datasets/{accepted.dataset_id}/runs/{accepted.run_id}")
    assert old.status_code == 200 and old.json()["status"] == "failed"
    assert api.client.get(f'/api/v1/datasets/{accepted.dataset_id}/runs/{new["run_id"]}').json()["status"] == "queued"
    assert api.client.get(f'/api/v1/datasets/{accepted.dataset_id + 1}/runs/{new["run_id"]}').status_code == 404
    assert api.client.post("/api/v1/datasets/9223372036854775807/runs").status_code == 404


@pytest.mark.parametrize("other", ["retry", "upload"])
def test_retry_competes_with_other_writers(api, other):
    old = api.seed()
    barrier = threading.Barrier(2)

    def create(kind):
        barrier.wait(timeout=5)
        try:
            return accept(api) if kind == "upload" else pipeline.retry(api.engine, api.store, old.dataset)
        except RunInProgress:
            return "busy"

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(create, kind) for kind in ("retry", other)]
        results = [future.result(timeout=15) for future in futures]
    assert results.count("busy") == 1


def test_exclusive_runtime_recovers_only_its_store_and_keeps_published(api):
    old = api.seed()
    interrupted = pipeline.retry(api.engine, api.store, old.dataset)
    other = api.seed(store_id=api.other, status="queued", active=False)
    runtime = PipelineRuntime(api.engine, api.store).start()
    try:
        assert state(api, interrupted["run_id"])["error_code"] == "process_interrupted"
        assert state(api, other.run)["status"] == "queued"
        assert state(api, old.run)["status"] == "succeeded"
        with pytest.raises(RuntimeError, match="one worker"):
            PipelineRuntime(api.engine, api.store).start()
        assert api.client.get("/api/v1/datasets/active").json()["active_run_id"] == old.run
    finally:
        runtime.close()
    with_runtime = PipelineRuntime(api.engine, api.store).start()
    with_runtime.close()


def test_real_background_upload_and_retry_publish_without_waiting_for_ml(api, monkeypatch):
    runtime = PipelineRuntime(api.engine, api.store).start()
    entered, release = threading.Event(), threading.Event()
    original = pipeline.run_pipeline

    def slow(*args, **kwargs):
        entered.set()
        assert release.wait(10)
        return original(*args, **kwargs)

    monkeypatch.setattr(pipeline, "run_pipeline", slow)
    futures = []

    def submit(run_id):
        future = runtime.submit(run_id)
        futures.append(future)

    app.dependency_overrides[get_runtime] = lambda: type("Scheduler", (), {
        "submit": staticmethod(submit), "ensure_owner": staticmethod(runtime.ensure_owner)})()
    try:
        response = upload(api)
        assert response.status_code == 202 and entered.wait(5)
        accepted = response.json()
        assert state(api, accepted["run_id"])["status"] == "running"
        assert api.client.get("/health").status_code == 200
        assert upload(api).status_code == 409
        release.set()
        futures[0].result(timeout=15)
        assert state(api, accepted["run_id"])["status"] == "succeeded"
        retry_response = api.client.post(f'/api/v1/datasets/{accepted["dataset_id"]}/runs')
        assert retry_response.status_code == 202
        futures[1].result(timeout=15)
        assert api.client.get("/api/v1/datasets/active").json()["active_run_id"] == retry_response.json()["run_id"]
    finally:
        release.set()
        runtime.close()


@pytest.mark.parametrize("params", [{"c_d": 1}, {"c_t": 1}, {"c_d": 0, "c_t": 1},
                                    {"c_d": "NaN", "c_t": 1}, {"c_d": 1, "c_t": "inf"}])
def test_preview_costs_must_be_a_finite_positive_pair(api, params):
    old = api.seed()
    response = api.client.get(f"/api/v1/products/{old.product}/recommendation", params=params)
    assert response.status_code == 422 and response.json()["error"]["code"] == "cost_invalid"


def test_runtime_not_started_rejects_upload_before_writing(api):
    app.dependency_overrides.pop(get_runtime)
    assert upload(api).status_code == 503
    with api.engine.connect() as connection:
        assert connection.execute(select(func.count()).select_from(Dataset).where(Dataset.store_id == api.store)).scalar_one() == 0


def test_scheduling_failure_is_recorded_and_allows_new_retry(api):
    accepted = accept(api)
    runtime = PipelineRuntime(api.engine, api.store)
    assert runtime.submit(accepted.run_id) is None
    assert state(api, accepted.run_id)["error_code"] == "scheduling_failed"
    assert pipeline.retry(api.engine, api.store, accepted.dataset_id)["run_id"] != accepted.run_id


def test_failure_does_not_change_already_finished_runs(api):
    old = api.seed()
    pipeline.fail(api.engine, api.store, old.run, "process_interrupted")
    assert state(api, old.run)["status"] == "succeeded"


def test_retry_old_unpublished_unit_cannot_replace_new_published_unit(api):
    accepted = accept(api, CSV.replace(b",kg,", b",g,"))
    pipeline.fail(api.engine, api.store, accepted.run_id, "pipeline_failed")
    old = api.seed(unit="kg")
    response = api.client.post(f"/api/v1/datasets/{accepted.dataset_id}/runs")
    assert response.status_code == 409 and response.json()["error"]["code"] == "product_unit_conflict"
    assert api.client.get("/api/v1/datasets/active").json()["active_run_id"] == old.run


def test_claim_concurrency_runs_ml_only_once(api):
    accepted = accept(api)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: pipeline.claim(api.engine, api.store, accepted.run_id), range(2)))
    assert results.count(accepted.dataset_id) == 1 and results.count(None) == 1


def test_lifespan_recovers_before_accepting_requests(api, monkeypatch):
    from fastapi.testclient import TestClient
    from app.config import Settings

    accepted = accept(api)
    pipeline.claim(api.engine, api.store, accepted.run_id)
    monkeypatch.setattr("app.main.get_settings", lambda: Settings(_env_file=None, store_id=api.store))
    monkeypatch.setattr("app.main.engine", api.engine)
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert app.state.pipeline_runtime.executor is not None
        assert state(api, accepted.run_id)["error_code"] == "process_interrupted"
    assert app.state.pipeline_runtime is None


def test_recommendation_is_scoped_to_store_and_frozen_published_pair(api):
    from datetime import timedelta
    from sqlalchemy import insert

    old = api.seed()
    new = api.seed(active=False)
    with api.engine.begin() as connection:
        for context, quantity in ((old, 3), (new, 9)):
            connection.execute(update(RunProduct).where(RunProduct.run_id == context.run)
                .values(result_status="fallback", warnings=["short_history"]))
            connection.execute(insert(ForecastQuantile), [{"dataset_id": context.dataset, "run_id": context.run,
                "product_id": context.product, "kind": "tomorrow", "method": "fallback_baseline",
                "forecast_origin_date": date(2026, 11, 2), "target_date": date(2026, 11, 2) + timedelta(days=1),
                "quantile_level": level, "value": quantity} for level in (.1, .5, .9)])
    switched = []

    def switch(connection, cursor, statement, parameters, context, executemany):
        if not switched and "dataset.id AS dataset_id" in statement and "pipeline_run.status" in statement:
            switched.append(True)
            with api.engine.begin() as writer:
                writer.execute(update(Dataset).where(Dataset.id == old.dataset).values(is_active=False))
                writer.execute(update(Dataset).where(Dataset.id == new.dataset).values(is_active=True, active_run_id=new.run))

    event.listen(api.engine, "after_cursor_execute", switch)
    path = f"/api/v1/products/{old.product}/recommendation?c_d=1&c_t=3"
    try:
        response = api.client.get(path)
    finally:
        event.remove(api.engine, "after_cursor_execute", switch)
    assert response.status_code == 200 and switched
    assert response.json()["run_id"] == old.run and response.json()["recommended_qty"] == 3
    app.dependency_overrides[get_store_id] = lambda: api.other
    assert api.client.get(path).status_code == 404


def test_output_validation_failure_has_safe_machine_code(api, monkeypatch):
    accepted = accept(api)

    def broken(*args, **kwargs):
        raise PipelineOutputError(["private product information"])

    monkeypatch.setattr(pipeline, "run_pipeline", broken)
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    assert state(api, accepted.run_id)["error_code"] == "ml_output_invalid"


def test_pipeline_exception_is_sanitized_and_old_result_survives(api, monkeypatch):
    old = api.seed()
    accepted = accept(api)

    def broken(*args, **kwargs):
        raise RuntimeError("private CSV content and SQL password")

    monkeypatch.setattr(pipeline, "run_pipeline", broken)
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    assert state(api, accepted.run_id)["error_code"] == "pipeline_failed"
    response = api.client.get(f"/api/v1/datasets/{accepted.dataset_id}")
    assert "private" not in response.text and "password" not in response.text
    assert api.client.get("/api/v1/datasets/active").json()["active_run_id"] == old.run


def test_store_recommendations_match_the_per_product_endpoint(api):
    rows = []
    for product in range(4):
        for day in pd.date_range("2026-01-01", periods=100):
            row = {"product_code": f"00{product}", "date": day.date().isoformat(),
                   "sale_qty": 10 + product + day.day_of_week, "quantity_unit": "normalized",
                   "product_name": f"Hang {product}"}
            row.update({f"hour_stockout_{hour:02d}": "0" for hour in range(24)})
            rows.append(row)
    accepted = accept(api, pd.DataFrame(rows).to_csv(index=False).encode())
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    products = api.client.get("/api/v1/products").json()["products"]
    saved, unsaved = products[0]["product_id"], products[1]["product_id"]
    assert api.client.put(f"/api/v1/products/{saved}/costs", json={"c_d": 1, "c_t": 3}).status_code == 200

    response = api.client.get("/api/v1/recommendations")
    assert response.status_code == 200, response.text
    body = response.json()
    active = api.client.get("/api/v1/datasets/active").json()
    assert (body["dataset_id"], body["run_id"]) == (active["dataset_id"], active["active_run_id"])
    assert [item["product_code"] for item in body["items"]] == ["000", "001", "002", "003"]
    assert body["assumptions"] == {"carryover_stock": "not_applied", "pack_rounding": "not_applied",
                                   "delivery": "before_opening"}
    for item in body["items"]:
        single = api.client.get(f'/api/v1/products/{item["product_id"]}/recommendation').json()
        assert body["target_date"] == single["target_date"]
        for field in ("unit", "costs", "alpha", "recommended_qty", "method", "result_status", "warnings"):
            assert item[field] == single[field], (item["product_id"], field)
        assert item["name"] == f'Hang {int(item["product_code"])}'
    by_id = {item["product_id"]: item for item in body["items"]}
    assert by_id[saved]["recommended_qty"] is not None and by_id[saved]["alpha"] == .75
    assert by_id[unsaved]["costs"] is None and by_id[unsaved]["recommended_qty"] is None
    # The forecast exists (method chosen per run by backtest); only the costs are missing.
    assert by_id[unsaved]["method"] in {"lightgbm_quantile", "moving_average_7"}


def test_store_recommendations_keep_unavailable_products_without_a_quantity(api):
    accepted = accept(api)
    pipeline.execute_run(api.engine, api.store, accepted.run_id)
    (item,) = api.client.get("/api/v1/recommendations").json()["items"]
    assert item["result_status"] == "unavailable" and item["recommended_qty"] is None
    assert item["method"] is None and item["warnings"]
