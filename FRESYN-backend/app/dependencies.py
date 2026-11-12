from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.engine import Engine

from app.database import engine
from app.config import Settings, get_settings
from app.services.errors import OwnershipLost, ServiceError


def get_engine() -> Engine:
    return engine


def get_store_id(settings: Annotated[Settings, Depends(get_settings)]) -> int:
    store_id = settings.store_id
    if store_id is None:
        raise ServiceError("store_not_configured", "Chưa cấu hình cửa hàng cho ứng dụng.")
    return store_id


def get_runtime(request: Request):
    runtime = getattr(request.app.state, "pipeline_runtime", None)
    if runtime is None or runtime.executor is None:
        raise ServiceError("pipeline_unavailable", "Bộ xử lý nền chưa sẵn sàng.")
    try:
        runtime.ensure_owner()
    except OwnershipLost:
        raise ServiceError("pipeline_unavailable", "Bộ xử lý đã mất quyền sở hữu cửa hàng; cần khởi động lại.") from None
    return runtime
