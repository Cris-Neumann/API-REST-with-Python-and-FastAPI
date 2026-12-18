import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import create_access_token
from app.models import User
from tests.integration.conftest import ADMIN_EMAIL, DISABLED_EMAIL, PASSWORD

TOKEN_URL = "/api/v1/auth/token"


def login(client: TestClient, email: str, password: str):
    return client.post(TOKEN_URL, data={"username": email, "password": password})


def test_login_returns_token(client: TestClient) -> None:
    response = login(client, ADMIN_EMAIL, PASSWORD)
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] > 0
    assert body["access_token"].count(".") == 2


@pytest.mark.parametrize(
    ("email", "password"),
    [(ADMIN_EMAIL, "wrong-password"), ("nobody@example.com", PASSWORD), (DISABLED_EMAIL, PASSWORD)],
    ids=["wrong-password", "unknown-email", "inactive-user"],
)
def test_login_rejections_share_one_response(client: TestClient, email: str, password: str) -> None:
    response = login(client, email, password)
    assert response.status_code == 401
    assert response.headers["content-type"] == "application/problem+json"
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json()["detail"] == "Incorrect email or password"


def test_login_requires_form_fields(client: TestClient) -> None:
    response = client.post(TOKEN_URL, data={})
    assert response.status_code == 422


def test_me_returns_current_user_without_password(
    client: TestClient, auth_headers: dict[str, str]
) -> None:
    response = client.get("/api/v1/auth/me", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["email"] == ADMIN_EMAIL
    assert body["is_superuser"] is True
    assert not any("password" in key for key in body)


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
def test_protected_routes_require_a_token(client: TestClient, url: str) -> None:
    response = client.get(url)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_garbage_token_is_rejected(client: TestClient) -> None:
    response = client.get("/api/v1/customers", headers={"Authorization": "Bearer garbage"})
    assert response.status_code == 401


def test_token_stops_working_when_user_is_deactivated(
    client: TestClient, db_session: Session
) -> None:
    user_id = db_session.scalar(select(User.id).where(User.email == ADMIN_EMAIL))
    token = create_access_token(str(user_id), get_settings())
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/v1/auth/me", headers=headers).status_code == 200

    db_session.execute(update(User).where(User.id == user_id).values(is_active=False))
    db_session.commit()
    try:
        assert client.get("/api/v1/auth/me", headers=headers).status_code == 401
    finally:
        db_session.execute(update(User).where(User.id == user_id).values(is_active=True))
        db_session.commit()


def test_openapi_declares_oauth2_security(client: TestClient) -> None:
    schemes = client.get("/openapi.json").json()["components"]["securitySchemes"]
    assert schemes["OAuth2PasswordBearer"]["flows"]["password"]["tokenUrl"] == TOKEN_URL
