import pytest
from pydantic import ValidationError

from app.core.config import Settings

SECRET = "s" * 32


def test_short_jwt_secret_is_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(jwt_secret_key="too-short", _env_file=None)


def test_missing_jwt_secret_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("JWT_SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_sql_server_url_with_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    settings = Settings(
        _env_file=None,
        jwt_secret_key=SECRET,
        db_host="db.internal",
        db_name="api_db",
        db_user="api_user",
        db_password="p@ss/word",
        db_trust_server_certificate=True,
    )
    url = settings.sqlalchemy_database_url
    assert url.drivername == "mssql+pyodbc"
    assert (url.host, url.port, url.database, url.username) == (
        "db.internal",
        1433,
        "api_db",
        "api_user",
    )
    assert url.password == "p@ss/word"  # special characters survive (no manual string concat)
    assert url.query == {"driver": "ODBC Driver 18 for SQL Server", "TrustServerCertificate": "yes"}
    assert "p@ss/word" not in str(url)  # the password is masked when the URL is printed


def test_sql_server_url_without_user_uses_integrated_auth(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("DATABASE_URL", raising=False)
    url = Settings(_env_file=None, jwt_secret_key=SECRET).sqlalchemy_database_url
    assert url.username is None
    assert url.query["TrustServerCertificate"] == "no"


def test_database_url_takes_precedence() -> None:
    settings = Settings(
        _env_file=None, jwt_secret_key=SECRET, database_url="sqlite:///./x.db", db_host="ignored"
    )
    assert settings.sqlalchemy_database_url.get_backend_name() == "sqlite"
