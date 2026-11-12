"""Backend owns run state and publication; fresyn_ml owns all model calculations."""

import hashlib
import json
import logging
from importlib.metadata import version

import pandas as pd
from sqlalchemy import func, insert, select, update

from fresyn_ml.data.working import DAILY_COLUMNS, HOURLY_COLUMNS
from fresyn_ml.pipeline import PipelineOutputError, load_pipeline_config, run_pipeline

from app.models import (Dataset, DatasetProduct, ForecastQuantile, PipelineRun, Product,
                        RecoveredDemand, RunProduct, SalesDaily, SalesHourly, Store)
from app.services.csv_import import RunInProgress, _check_units, _insert_batches
from app.services.datasets import require_store
from app.services.errors import OwnershipLost, ServiceError
from app.services.pipeline_output import storage_rows

logger = logging.getLogger(__name__)
STEPS = {"recovery", "features", "backtest", "forecast", "validate"}


def _lock(connection, store_id, run_id):
    connection.execute(select(Store.id).where(Store.id == store_id).with_for_update())
    return connection.execute(select(PipelineRun.__table__).join(Dataset, Dataset.id == PipelineRun.dataset_id)
        .where(PipelineRun.id == run_id, Dataset.store_id == store_id).with_for_update(of=PipelineRun))\
        .mappings().one_or_none()


def run_status(engine, store_id, dataset_id, run_id):
    with engine.connect() as connection:
        row = connection.execute(select(PipelineRun.__table__).join(Dataset, Dataset.id == PipelineRun.dataset_id)
            .where(PipelineRun.id == run_id, PipelineRun.dataset_id == dataset_id,
                   Dataset.store_id == store_id)).mappings().one_or_none()
        if row is None:
            raise ServiceError("not_found", "Không tìm thấy lượt xử lý.")
        return {"run_id": row["id"], "status": row["status"], "step": row["step"],
                "started_at": row["started_at"], "finished_at": row["finished_at"], "error": row["error_code"]}


def retry(engine, store_id, dataset_id, *, check_owner=None):
    with engine.begin() as connection:
        connection.execute(select(Store.id).where(Store.id == store_id).with_for_update())
        require_store(connection, store_id)
        if check_owner is not None:
            check_owner()
        dataset = connection.execute(select(Dataset.id).where(Dataset.id == dataset_id,
            Dataset.store_id == store_id)).scalar_one_or_none()
        if dataset is None:
            raise ServiceError("not_found", "Không tìm thấy bộ dữ liệu.")
        busy = connection.execute(select(PipelineRun.id).join(Dataset, Dataset.id == PipelineRun.dataset_id)
            .where(Dataset.store_id == store_id, PipelineRun.status.in_(("queued", "running"))).limit(1)).first()
        if busy:
            raise RunInProgress()
        incoming = connection.execute(select(Product.external_code, DatasetProduct.unit)
            .join(DatasetProduct, DatasetProduct.product_id == Product.id)
            .where(DatasetProduct.dataset_id == dataset_id)).all()
        _check_units(connection, store_id, {code: {"unit": unit} for code, unit in incoming})
        run_id = connection.execute(insert(PipelineRun).values(dataset_id=dataset_id, status="queued")
            .returning(PipelineRun.id)).scalar_one()
        if check_owner is not None:
            check_owner()
    return {"dataset_id": dataset_id, "run_id": run_id, "status": "queued"}


def claim(engine, store_id, run_id):
    with engine.begin() as connection:
        run = _lock(connection, store_id, run_id)
        if run is None or run["status"] != "queued":
            return None
        connection.execute(update(PipelineRun).where(PipelineRun.id == run_id,
            PipelineRun.status == "queued").values(status="running", started_at=func.now()))
        return run["dataset_id"]


def progress(engine, store_id, run_id, step):
    if step not in STEPS:
        raise PipelineOutputError(["Unknown progress step"])
    with engine.begin() as connection:
        run = _lock(connection, store_id, run_id)
        if run is None or run["status"] != "running":
            raise ServiceError("run_not_ready", "Lượt xử lý đã kết thúc.")
        connection.execute(update(PipelineRun).where(PipelineRun.id == run_id).values(step=step))


def fail(engine, store_id, run_id, code):
    with engine.begin() as connection:
        run = _lock(connection, store_id, run_id)
        if run is not None and run["status"] in ("queued", "running"):
            connection.execute(update(PipelineRun).where(PipelineRun.id == run_id)
                .values(status="failed", error_code=code, finished_at=func.now()))


def recover_interrupted(engine, store_id):
    """Call only after acquiring exclusive process ownership of this store."""
    with engine.begin() as connection:
        connection.execute(select(Store.id).where(Store.id == store_id).with_for_update())
        require_store(connection, store_id)
        runs = select(PipelineRun.id).join(Dataset, Dataset.id == PipelineRun.dataset_id).where(
            Dataset.store_id == store_id, PipelineRun.status.in_(("queued", "running")))
        connection.execute(update(PipelineRun).where(PipelineRun.id.in_(runs))
            .values(status="failed", error_code="process_interrupted", finished_at=func.now()))


def load_input(engine, dataset_id, config):
    with engine.connect() as connection:
        mapping = connection.execute(select(Product.id, Product.external_code, DatasetProduct.unit)
            .join(DatasetProduct, DatasetProduct.product_id == Product.id)
            .where(DatasetProduct.dataset_id == dataset_id)).all()
        product_ids = {code: product_id for product_id, code, _ in mapping}
        codes = {product_id: code for product_id, code, _ in mapping}
        units = {product_id: unit for product_id, _, unit in mapping}
        daily_rows = connection.execute(select(SalesDaily.__table__).where(SalesDaily.dataset_id == dataset_id)
            .order_by(SalesDaily.product_id, SalesDaily.sales_date)).mappings().all()
        hourly_rows = connection.execute(select(SalesHourly.__table__).where(SalesHourly.dataset_id == dataset_id)
            .order_by(SalesHourly.product_id, SalesHourly.sales_date, SalesHourly.hour)).mappings().all()
    daily = pd.DataFrame([{"product_code": codes[row["product_id"]], "date": pd.Timestamp(row["sales_date"]),
                          "sale_qty": float(row["sale_qty"]), "quantity_unit": units[row["product_id"]]}
                         for row in daily_rows], columns=DAILY_COLUMNS)
    start, end = config.selling_hours
    hourly = pd.DataFrame([{"product_code": codes[row["product_id"]], "date": pd.Timestamp(row["sales_date"]),
                           "hour": row["hour"], "sale_qty": float(row["sale_qty"]) if row["sale_qty"] is not None else float("nan"),
                           "is_stockout": row["is_stockout"], "in_selling_hours": start <= row["hour"] <= end}
                          for row in hourly_rows], columns=HOURLY_COLUMNS)
    daily["date"] = pd.to_datetime(daily["date"])
    # Preserve exact stored quantities for the publication boundary; ML uses floats.
    daily["stored_qty"] = [row["sale_qty"] for row in daily_rows]
    hourly["date"] = pd.to_datetime(hourly["date"])
    hourly["is_stockout"] = pd.array(hourly["is_stockout"], dtype="boolean")
    return daily, hourly, product_ids


def publish(engine, store_id, dataset_id, run_id, result, daily, config, product_ids, *, check_owner=None):
    products, recovered, quantiles = storage_rows(result, daily, config, product_ids,
        dataset_id=dataset_id, run_id=run_id)
    model = result.metadata.get("model_b") or {}
    settings = {"pipeline": result.metadata["config"], "model": model.get("model"), "features": model.get("features")}
    config_hash = hashlib.sha256(json.dumps(settings, sort_keys=True, allow_nan=False).encode()).hexdigest()
    with engine.begin() as connection:
        run = _lock(connection, store_id, run_id)
        if check_owner is not None:
            check_owner()
        if run is None or run["dataset_id"] != dataset_id or run["status"] != "running":
            return False
        for model, rows in ((RunProduct, products), (RecoveredDemand, recovered), (ForecastQuantile, quantiles)):
            _insert_batches(connection, model, iter(rows))
        connection.execute(update(PipelineRun).where(PipelineRun.id == run_id).values(
            status="succeeded", step="validate", finished_at=func.now(), error_code=None,
            run_metadata=result.metadata, config_hash=config_hash, code_version=f"fresyn-ml/{version('fresyn-ml')}"))
        connection.execute(update(Dataset).where(Dataset.store_id == store_id, Dataset.is_active,
            Dataset.id != dataset_id).values(is_active=False))
        connection.execute(update(Dataset).where(Dataset.id == dataset_id)
            .values(is_active=True, active_run_id=run_id))
    return True


def execute_run(engine, store_id, run_id, *, check_owner=None):
    def checkpoint(step=None):
        if check_owner is not None:
            check_owner()
        if step is not None:
            progress(engine, store_id, run_id, step)

    try:
        checkpoint()
        dataset_id = claim(engine, store_id, run_id)
        if dataset_id is None:
            return
        config = load_pipeline_config()
        daily, hourly, product_ids = load_input(engine, dataset_id, config)
        checkpoint()
        result = run_pipeline(daily, hourly, config=config, progress=checkpoint)
        publish(engine, store_id, dataset_id, run_id, result, daily, config, product_ids, check_owner=check_owner)
    except OwnershipLost:
        logger.error("Pipeline stopped: ownership lost")
    except Exception as error:
        logger.error("Pipeline failed: %s", type(error).__name__)
        try:
            checkpoint()
            fail(engine, store_id, run_id, "ml_output_invalid" if isinstance(error, PipelineOutputError) else "pipeline_failed")
        except Exception as failure:
            # Leave it unfinished: startup recovery retries recording the failure.
            logger.error("Could not record pipeline failure: %s", type(failure).__name__)
