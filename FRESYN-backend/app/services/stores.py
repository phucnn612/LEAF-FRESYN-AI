from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import insert
from sqlalchemy.engine import Engine

from app.models import Store


def create_store(engine: Engine, *, name: str, timezone: str) -> int:
    name, timezone = name.strip(), timezone.strip()
    if not name:
        raise ValueError("Tên cửa hàng không được để trống.")
    try:
        ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise ValueError("Múi giờ phải là tên IANA hợp lệ.") from error
    with engine.begin() as connection:
        return connection.execute(insert(Store).values(name=name, timezone=timezone).returning(Store.id)).scalar_one()
