"""Tests de clientes, productos y health check."""

from sqlalchemy.exc import OperationalError

from app.database import get_db
from app.main import app


def test_list_customers(client, auth_headers):
    response = client.get("/api/v1/customers", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 3
    assert [c["id"] for c in body["items"]] == [1, 2, 3]  # ordenados por id


def test_filter_customers_by_country_with_accents(client, auth_headers):
    body = client.get("/api/v1/customers", params={"country": "Perú"}, headers=auth_headers).json()
    assert body["total"] == 1
    assert body["items"][0]["last_name"] == "González"


def test_pagination(client, auth_headers):
    first = client.get("/api/v1/customers", params={"limit": 2}, headers=auth_headers).json()
    second = client.get(
        "/api/v1/customers", params={"limit": 2, "offset": 2}, headers=auth_headers
    ).json()
    assert [c["id"] for c in first["items"]] == [1, 2]
    assert [c["id"] for c in second["items"]] == [3]
    assert first["total"] == second["total"] == 3


def test_invalid_query_params_return_422(client, auth_headers):
    assert (
        client.get("/api/v1/customers", params={"limit": 500}, headers=auth_headers).status_code
        == 422
    )
    assert (
        client.get("/api/v1/products", params={"offset": -1}, headers=auth_headers).status_code
        == 422
    )


def test_get_customer_by_id(client, auth_headers):
    response = client.get("/api/v1/customers/1", headers=auth_headers)
    assert response.status_code == 200
    assert response.json()["first_name"] == "Juan"


def test_unknown_customer_returns_404(client, auth_headers):
    assert client.get("/api/v1/customers/999", headers=auth_headers).status_code == 404


def test_invalid_id_returns_422(client, auth_headers):
    assert client.get("/api/v1/customers/abc", headers=auth_headers).status_code == 422
    assert client.get("/api/v1/products/0", headers=auth_headers).status_code == 422


def test_list_and_filter_products(client, auth_headers):
    body = client.get(
        "/api/v1/products", params={"origin_country": "China"}, headers=auth_headers
    ).json()
    assert body["total"] == 1
    assert body["items"][0]["name"] == "martillo"


def test_get_product_and_404(client, auth_headers):
    assert client.get("/api/v1/products/2", headers=auth_headers).json()["name"] == "papel mural"
    assert client.get("/api/v1/products/999", headers=auth_headers).status_code == 404


def test_health_ok(client):
    assert client.get("/health").json() == {"status": "ok", "database": "ok"}


def test_health_reports_503_when_database_is_down(client):
    class BrokenSession:
        def execute(self, *args):
            raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    app.dependency_overrides[get_db] = lambda: BrokenSession()
    try:
        response = client.get("/health")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
    assert "connection refused" not in response.text  # no se filtran detalles internos
