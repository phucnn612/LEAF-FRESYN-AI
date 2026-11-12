from typing import Annotated

from fastapi import Depends
from sqlalchemy.engine import Engine

from app.database import engine
from app.config import Settings, get_settings
from app.services.errors import ServiceError


def get_engine() -> Engine:
    return engine


def get_store_id(settings: Annotated[Settings, Depends(get_settings)]) -> int:
    store_id = settings.store_id
    if store_id is None:
        raise ServiceError("store_not_configured", "Chưa cấu hình cửa hàng cho ứng dụng.")
    return store_id
