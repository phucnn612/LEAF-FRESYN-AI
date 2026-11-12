from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://fresyn:fresyn_local@localhost:55432/fresyn"
    store_id: int | None = Field(default=None, gt=0, le=9223372036854775807)
    import_timeout_seconds: float = Field(default=120, gt=0, allow_inf_nan=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
