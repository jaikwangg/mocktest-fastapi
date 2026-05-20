from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Patient Appointment Integration Service"
    database_url: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/health_link"
    )
    db_min_size: int = 5
    db_max_size: int = 30
    external_timeout_seconds: float = 2.0
    hospital_api_keys: str = Field(
        default="BKK-GENERAL:change-me-bkk,CHIANGMAI-CARE:change-me-cnx"
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
