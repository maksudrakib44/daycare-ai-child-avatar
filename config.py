import os
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    GEMINI_API_KEY: str
    TEXT_VISION_MODEL: str = "gemini-2.5-flash"
    PRIMARY_MODEL: str = "imagen-4.0-generate-001"
    SECONDARY_MODEL: str = "imagen-4.0-fast-generate-001"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()