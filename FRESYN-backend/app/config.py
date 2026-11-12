from functools import lru_cache
from urllib.parse import urlsplit

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, field_validator


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "postgresql+psycopg://fresyn:fresyn_local@localhost:55432/fresyn"
    store_id: int | None = Field(default=None, gt=0, le=9223372036854775807)
    import_timeout_seconds: float = Field(default=120, gt=0, allow_inf_nan=False)
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"])

    @field_validator("cors_origins")
    @classmethod
    def exact_origins(cls, values):
        for value in values:
            url = urlsplit(value)
            # Origins have no path (including trailing slash), user info or wildcards.
            if (url.scheme not in ("http", "https") or not url.hostname or "*" in value
                    or url.username is not None or url.password is not None
                    or value != f"{url.scheme}://{url.netloc}" or url.netloc.endswith(":")
                    or any(char.isspace() for char in value)):
                raise ValueError("CORS origins must be explicit HTTP(S) origins without paths")
            if url.port is not None and url.port == 0:
                raise ValueError("CORS origin port must be positive")
        return values


@lru_cache
def get_settings() -> Settings:
    return Settings()
