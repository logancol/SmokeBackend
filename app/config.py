from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra="ignore",
        env_ignore_empty = True,
    )
    ENVIRONMENT: Literal["local", "production"] = "local"
    REDIS_URL: str = "redis://localhost:6379/0"
    PROJECT_NAME: str = "Moby Backend"
settings = Settings()