"""Cross-cutting behaviour: health checks, error handling, request ids, CORS, migrations."""

from collections.abc import Iterator
from typing import Any

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.api.deps import get_customer_service
from app.db.base import Base
from app.db.session import get_db, get_engine
from app.main import app


@pytest.fixture
def override() -> Iterator[dict[Any, Any]]:
    yield app.dependency_overrides
    app.dependency_overrides.clear()


def test_liveness(client: TestClient) -> None:
    assert client.get("/health/live").json() == {"status": "ok"}


def test_readiness_checks_the_database(client: TestClient) -> None:
    assert client.get("/health/ready").json() == {"status": "ok", "database": "ok"}


def test_readiness_reports_503_when_database_is_down(
    client: TestClient, override: dict[Any, Any]
) -> None:
    class BrokenSession:
        def execute(self, *_: object) -> None:
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    override[get_db] = lambda: BrokenSession()
    response = client.get("/health/ready")
    assert response.status_code == 503
    assert "connection refused" not in response.text  # no internal details leak


def test_unexpected_error_returns_generic_problem_with_request_id(
    client: TestClient, auth_headers: dict[str, str], override: dict[Any, Any]
) -> None:
    def boom() -> None:
        raise RuntimeError("secret internal detail")

    override[get_customer_service] = boom
    response = client.get("/api/v1/customers", headers=auth_headers)
    assert response.status_code == 500
    body = response.json()
    assert "secret internal detail" not in response.text
    assert body["request_id"] == response.headers["x-request-id"]


def test_request_id_is_propagated(client: TestClient) -> None:
    response = client.get("/health/live", headers={"X-Request-ID": "abc-123"})
    assert response.headers["x-request-id"] == "abc-123"


def test_unsafe_request_id_is_replaced(client: TestClient) -> None:
    response = client.get("/health/live", headers={"X-Request-ID": "bad id\r\ninjected"})
    assert response.headers["x-request-id"] != "bad id\r\ninjected"
    assert len(response.headers["x-request-id"]) == 32


def test_unknown_route_returns_problem_json(client: TestClient) -> None:
    response = client.get("/nope")
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"


def test_cors_allows_configured_origin_only(client: TestClient) -> None:
    allowed = client.get("/health/live", headers={"Origin": "http://localhost:3000"})
    denied = client.get("/health/live", headers={"Origin": "https://evil.example"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-origin" not in denied.headers


def test_models_and_migrations_are_in_sync() -> None:
    with get_engine().connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    assert diff == [], f"Models differ from migrations, generate a new revision: {diff}"
