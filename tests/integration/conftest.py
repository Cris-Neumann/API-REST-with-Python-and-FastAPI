"""Integration fixtures: a real database built with the Alembic migrations + the HTTP stack."""

from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import get_engine, get_session_factory
from app.main import app
from app.models import Customer, Product, User

ROOT = Path(__file__).resolve().parents[2]
PASSWORD = "correct-horse-battery-staple"
ADMIN_EMAIL = "admin@example.com"
DISABLED_EMAIL = "disabled@example.com"


def pytest_collection_modifyitems(items: list[pytest.Item]) -> None:
    for item in items:
        if "integration" in item.path.parts:
            item.add_marker(pytest.mark.integration)


def alembic_config() -> Config:
    config = Config(str(ROOT / "alembic.ini"))
    config.attributes["configure_logger"] = False
    return config


@pytest.fixture(scope="session", autouse=True)
def database() -> Iterator[None]:
    """Migrate up, seed once (the API is read-only), and migrate down at the end."""
    command.upgrade(alembic_config(), "head")
    with get_session_factory()() as session:
        _seed(session)
    yield
    get_engine().dispose()
    command.downgrade(alembic_config(), "base")


def _seed(session: Session) -> None:
    session.add_all(
        [
            Customer(
                national_id="11",
                first_name="Juan",
                last_name="Pérez",
                age=45,
                country="Chile",
                monthly_income=2_300_000,
            ),
            Customer(
                national_id="22",
                first_name="María",
                last_name="González",
                age=53,
                country="Perú",
                monthly_income=1_250_000,
            ),
            Customer(
                national_id="33",
                first_name="Fernando",
                last_name="Frei",
                age=37,
                country="Chile",
                monthly_income=8_000_000,
            ),
            Product(
                name="martillo",
                stock_quantity=360,
                origin_country="China",
                destination_city="Santiago",
                sale_price=90_000,
            ),
            Product(
                name="papel mural",
                stock_quantity=150,
                origin_country="India",
                destination_city="Rancagua",
                sale_price=22_000,
            ),
            User(
                email=ADMIN_EMAIL,
                hashed_password=hash_password(PASSWORD),
                is_active=True,
                is_superuser=True,
            ),
            User(
                email=DISABLED_EMAIL,
                hashed_password=hash_password(PASSWORD),
                is_active=False,
                is_superuser=False,
            ),
        ]
    )
    session.commit()


@pytest.fixture
def db_session() -> Iterator[Session]:
    with get_session_factory()() as session:
        yield session


@pytest.fixture(scope="session")
def client() -> Iterator[TestClient]:
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def auth_headers(client: TestClient) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/token", data={"username": ADMIN_EMAIL, "password": PASSWORD}
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
