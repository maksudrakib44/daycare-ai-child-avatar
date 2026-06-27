import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    OPENAI_API_KEY: str
    TEXT_VISION_MODEL: str = "gpt-4o-mini"
    PRIMARY_MODEL: str = "gpt-image-2"
    SECONDARY_MODEL: str = "gpt-image-2"
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    SERVICE_BASE_URL: str = "http://localhost:8000"
    # Optional S3 / object storage settings. If not provided, storage uploads will be disabled.
    S3_BUCKET: str | None = None
    S3_REGION: str | None = None
    S3_ACCESS_KEY_ID: str | None = None
    S3_SECRET_ACCESS_KEY: str | None = None
    S3_ENDPOINT_URL: str | None = None
    S3_USE_SSL: bool = True

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()