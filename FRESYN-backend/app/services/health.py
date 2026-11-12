from sqlalchemy import text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import SQLAlchemyError

from app.services.errors import ServiceError


def database_health(engine: Engine) -> dict[str, str]:
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        raise ServiceError("database_unavailable", "Chưa kết nối được cơ sở dữ liệu.") from error
    return {"status": "ok", "database": "ok"}
