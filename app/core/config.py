from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "API de Mascaramento e Anonimização de Dados"
    app_version: str = "1.0.0"
    rate_limit: str = "100/minute"
    hash_salt: str = "change-me-in-production"

    model_config = SettingsConfigDict(env_file=".env", env_prefix="MASK_API_", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
