from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "Clinic Booking API"
    database_url: str = "postgresql://postgres:postgres@localhost:5433/clinic_booking"
    test_database_url: str = "postgresql://postgres:postgres@localhost:5433/clinic_booking_test"


settings = Settings()

