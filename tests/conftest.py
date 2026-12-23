"""Preparación común de los tests.

Las variables de entorno se definen ANTES de importar la app, porque app/config.py las lee
al importarse. Los tests usan una base SQLite temporal y no necesitan SQL Server ni Redis.
"""

import os
import tempfile
from pathlib import Path

_tmp = Path(tempfile.mkdtemp(prefix="api-tests-"))
os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{(_tmp / 'test.db').as_posix()}"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-with-at-least-32-characters!"
os.environ["REDIS_URL"] = ""  # caché desactivada salvo en tests/test_cache.py

import pytest
from fastapi.testclient import TestClient

from app.database import Base, SessionLocal, engine
from app.main import app
from app.models import Customer, Product, User
from app.security import hash_password

PASSWORD = "correct-horse-battery-staple"


@pytest.fixture(scope="session", autouse=True)
def database():
    """Crea las tablas y carga unos pocos datos una sola vez para todos los tests."""
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        db.add_all(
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
                    email="admin@example.com",
                    hashed_password=hash_password(PASSWORD),
                    is_active=True,
                    is_superuser=True,
                ),
                User(
                    email="disabled@example.com",
                    hashed_password=hash_password(PASSWORD),
                    is_active=False,
                    is_superuser=False,
                ),
            ]
        )
        db.commit()
    yield
    engine.dispose()


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture(scope="session")
def auth_headers(client):
    """Cabecera con un token válido del usuario admin."""
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "admin@example.com", "password": PASSWORD},
    )
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
