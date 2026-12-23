"""Configuración de la app. Todo se lee desde variables de entorno o desde el archivo .env."""

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["local", "test", "production"] = "local"

    # Ejemplos en .env.example (SQL Server o SQLite).
    database_url: str

    # Clave para firmar los tokens JWT. Obligatoria y de al menos 32 caracteres.
    jwt_secret_key: str = Field(min_length=32)
    access_token_expire_minutes: int = 15

    # Redis es opcional: si REDIS_URL está vacío, la caché simplemente no se usa.
    redis_url: str | None = None
    cache_ttl_seconds: int = 60

    # Contraseña para los usuarios de ejemplo que crea scripts/setup_db.py.
    seed_user_password: str | None = None


settings = Settings()
