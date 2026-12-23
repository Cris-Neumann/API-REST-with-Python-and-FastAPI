"""Tests del login y de la protección de rutas."""

import pytest
from sqlalchemy import update

from app.database import SessionLocal
from app.models import User
from app.security import create_access_token, hash_password, verify_password
from tests.conftest import PASSWORD

TOKEN_URL = "/api/v1/auth/token"


def test_password_is_stored_as_hash():
    hashed = hash_password("my-password")
    assert hashed != "my-password"
    assert verify_password("my-password", hashed)
    assert not verify_password("wrong", hashed)


def test_login_returns_token(client):
    response = client.post(TOKEN_URL, data={"username": "admin@example.com", "password": PASSWORD})
    assert response.status_code == 200
    assert response.json()["token_type"] == "bearer"


@pytest.mark.parametrize(
    ("email", "password"),
    [
        ("admin@example.com", "wrong-password"),
        ("nobody@example.com", PASSWORD),
        ("disabled@example.com", PASSWORD),  # usuario desactivado
    ],
)
def test_login_failures_return_401_with_same_message(client, email, password):
    response = client.post(TOKEN_URL, data={"username": email, "password": password})
    assert response.status_code == 401
    assert response.json()["detail"] == "Incorrect email or password"


@pytest.mark.parametrize(
    "url",
    [
        "/api/v1/customers",
        "/api/v1/customers/1",
        "/api/v1/products",
        "/api/v1/products/1",
        "/api/v1/auth/me",
    ],
)
def test_routes_require_token(client, url):
    assert client.get(url).status_code == 401


def test_invalid_token_is_rejected(client):
    response = client.get("/api/v1/customers", headers={"Authorization": "Bearer not-a-token"})
    assert response.status_code == 401


def test_expired_token_is_rejected(client):
    token = create_access_token(user_id=1, expires_minutes=-1)
    response = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_me_returns_user_without_password(client, auth_headers):
    body = client.get("/api/v1/auth/me", headers=auth_headers).json()
    assert body["email"] == "admin@example.com"
    assert "hashed_password" not in body


def test_token_stops_working_when_user_is_deactivated(client, auth_headers):
    def set_active(value):
        with SessionLocal() as db:
            db.execute(
                update(User).where(User.email == "admin@example.com").values(is_active=value)
            )
            db.commit()

    set_active(False)
    try:
        assert client.get("/api/v1/auth/me", headers=auth_headers).status_code == 401
    finally:
        set_active(True)
