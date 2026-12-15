"""Configuración de entorno (sin secretos reales en el repo)."""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "AsambleaSegura API"
    app_version: str = "0.2.0"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://asamblea:asamblea@db:5432/asambleasegura"
    llm_provider: str = "fake"  # fake | real
    llm_api_key: str = ""
    use_fake_use_cases: bool = True
    cors_origins: str = "*"


@lru_cache
def get_settings() -> Settings:
    return Settings()
