"""Typed application settings, loaded from environment variables and an optional ``.env``."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Customers & Products API"
    app_version: str = "1.0.0"
    environment: Literal["local", "test", "production"] = "local"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(default_factory=list)

    # Database: a full DATABASE_URL wins over the individual SQL Server parts.
    database_url: str | None = None
    db_host: str = "localhost"
    db_port: int = 1433
    db_name: str = "api_db"
    db_user: str | None = None  # None -> SQLAlchemy uses Windows integrated auth
    db_password: SecretStr | None = None
    db_driver: str = "ODBC Driver 18 for SQL Server"
    db_trust_server_certificate: bool = False
    db_pool_size: int = Field(default=5, ge=1)
    db_max_overflow: int = Field(default=10, ge=0)
    db_pool_recycle_seconds: int = Field(default=1800, ge=60)

    # No default: the app refuses to start without a real secret.
    jwt_secret_key: SecretStr = Field(min_length=32)
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    jwt_issuer: str = "customers-products-api"
    jwt_audience: str = "customers-products-api"
    access_token_expire_minutes: int = Field(default=15, gt=0, le=1440)

    @property
    def sqlalchemy_database_url(self) -> URL:
        if self.database_url:
            return make_url(self.database_url)
        return URL.create(
            "mssql+pyodbc",
            username=self.db_user or None,
            password=self.db_password.get_secret_value() if self.db_password else None,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
            query={
                "driver": self.db_driver,
                "TrustServerCertificate": "yes" if self.db_trust_server_certificate else "no",
            },
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
