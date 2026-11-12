from sqlalchemy import func, select
from sqlalchemy.engine import Connection, Engine

from app.models import Dataset, DatasetProduct, PipelineRun, Store
from app.services.errors import ServiceError


def require_store(connection: Connection, store_id: int):
    if connection.execute(select(Store.id).where(Store.id == store_id)).scalar_one_or_none() is None:
        raise ServiceError("not_found", "Không tìm thấy cửa hàng.")


def active_context(connection: Connection, store_id: int):
    require_store(connection, store_id)
    # Freeze this pair once; subsequent reads use these IDs even if publication changes.
    active = connection.execute(select(
        Dataset.id.label("dataset_id"), Dataset.active_run_id.label("run_id"), PipelineRun.status,
    ).join(PipelineRun, (PipelineRun.id == Dataset.active_run_id) & (PipelineRun.dataset_id == Dataset.id))
      .where(Dataset.store_id == store_id, Dataset.is_active)).mappings().one_or_none()
    if active is not None:
        if active["status"] != "succeeded":
            raise ServiceError("internal_error", "Dữ liệu đang phục vụ không hợp lệ.")
        return active
    latest = connection.execute(select(PipelineRun.status).join(Dataset, Dataset.id == PipelineRun.dataset_id)
        .where(Dataset.store_id == store_id)
        .order_by(PipelineRun.created_at.desc(), PipelineRun.id.desc()).limit(1)).scalar_one_or_none()
    if latest is None:
        raise ServiceError("not_found", "Chưa có bộ dữ liệu đang phục vụ.")
    if latest == "failed":
        raise ServiceError("run_failed", "Lượt xử lý đã thất bại; chưa có kết quả được công bố.")
    raise ServiceError("run_not_ready", "Chưa có kết quả được công bố.")


def _status(connection: Connection, store_id: int, dataset_id: int, published_run_id=None):
    dataset = connection.execute(select(Dataset.__table__).where(
        Dataset.id == dataset_id, Dataset.store_id == store_id,
    )).mappings().one_or_none()
    if dataset is None:
        raise ServiceError("not_found", "Không tìm thấy bộ dữ liệu.")
    query = select(PipelineRun.__table__).where(PipelineRun.dataset_id == dataset_id)
    if published_run_id is not None:
        query = query.where(PipelineRun.id == published_run_id)
    run = connection.execute(query.order_by(PipelineRun.created_at.desc(), PipelineRun.id.desc()).limit(1)).mappings().one_or_none()
    if run is None:
        raise ServiceError("internal_error", "Bộ dữ liệu chưa có lượt xử lý hợp lệ.")
    products = connection.execute(select(func.count()).select_from(DatasetProduct)
        .where(DatasetProduct.dataset_id == dataset_id)).scalar_one()
    return {"dataset_id": dataset_id, "file_name": dataset["file_name"], "uploaded_at": dataset["uploaded_at"],
            "is_active": dataset["is_active"], "active_run_id": dataset["active_run_id"],
            "summary": {"rows": dataset["row_count"], "products": products,
                        "date_min": dataset["date_min"], "date_max": dataset["date_max"]},
            "run": {"run_id": run["id"], "status": run["status"], "step": run["step"],
                    "started_at": run["started_at"], "finished_at": run["finished_at"], "error": run["error_code"]}}


def dataset_status(engine: Engine, store_id: int, dataset_id: int):
    with engine.connect() as connection:
        require_store(connection, store_id)
        return _status(connection, store_id, dataset_id)


def active_dataset(engine: Engine, store_id: int):
    with engine.connect() as connection:
        active = active_context(connection, store_id)
        result = _status(connection, store_id, active["dataset_id"], active["run_id"])
        # A newer publication must not change the pair selected for this response.
        result.update(is_active=True, active_run_id=active["run_id"])
        return result
