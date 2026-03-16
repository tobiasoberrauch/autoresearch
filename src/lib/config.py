from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://localhost:5432/material_discovery"
    REDIS_URL: str = "redis://localhost:6379"
    ECHA_API_KEY: str = ""
    EPA_API_KEY: str = ""
    CACHE_TTL_HOURS: int = 24
    CACHE_STALE_HOURS: int = 48
    ML_MODEL_DIR: str = "./models"
    PHYSICS_WORKER_TIMEOUT: int = 1800
    SECRET_KEY: str = "change-me-in-production"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache
def get_settings() -> Settings:
    return Settings()
