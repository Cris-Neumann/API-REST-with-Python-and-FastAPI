"""Customers and products expose the same contract, so they share the same tests."""

import pytest
from fastapi.testclient import TestClient

RESOURCES = [
    pytest.param("/api/v1/customers", "country", "Chile", 3, 2, id="customers"),
    pytest.param("/api/v1/products", "origin_country", "China", 2, 1, id="products"),
]


@pytest.mark.parametrize(("url", "filter_name", "filter_value", "total", "filtered"), RESOURCES)
class TestCatalog:
    def test_list_is_paginated_and_ordered(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        url: str,
        filter_name: str,
        filter_value: str,
        total: int,
        filtered: int,
    ) -> None:
        body = client.get(url, headers=auth_headers).json()
        assert body["total"] == total
        assert (body["limit"], body["offset"]) == (50, 0)
        ids = [item["id"] for item in body["items"]]
        assert ids == sorted(ids)

    def test_pages_do_not_overlap(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        url: str,
        filter_name: str,
        filter_value: str,
        total: int,
        filtered: int,
    ) -> None:
        first = client.get(url, params={"limit": 1, "offset": 0}, headers=auth_headers).json()
        second = client.get(url, params={"limit": 1, "offset": 1}, headers=auth_headers).json()
        assert len(first["items"]) == len(second["items"]) == 1
        assert first["items"][0]["id"] != second["items"][0]["id"]
        assert first["total"] == total

    def test_filter(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        url: str,
        filter_name: str,
        filter_value: str,
        total: int,
        filtered: int,
    ) -> None:
        body = client.get(url, params={filter_name: filter_value}, headers=auth_headers).json()
        assert body["total"] == filtered
        assert all(item[filter_name] == filter_value for item in body["items"])

    def test_filter_without_matches_returns_empty_page(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        url: str,
        filter_name: str,
        filter_value: str,
        total: int,
        filtered: int,
    ) -> None:
        response = client.get(url, params={filter_name: "Narnia"}, headers=auth_headers)
        assert response.status_code == 200
        assert response.json() == {"items": [], "total": 0, "limit": 50, "offset": 0}

    @pytest.mark.parametrize(
        "params", [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"unknown": "x"}]
    )
    def test_invalid_query_params_are_rejected(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        params: dict[str, int | str],
        url: str,
        filter_name: str,
        filter_value: str,
        total: int,
        filtered: int,
    ) -> None:
        response = client.get(url, params=params, headers=auth_headers)
        assert response.status_code == 422
        body = response.json()
        assert response.headers["content-type"] == "application/problem+json"
        assert body["errors"]

    def test_get_by_id_returns_a_single_object(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        url: str,
        filter_name: str,
        filter_value: str,
        total: int,
        filtered: int,
    ) -> None:
        first_id = client.get(url, headers=auth_headers).json()["items"][0]["id"]
        response = client.get(f"{url}/{first_id}", headers=auth_headers)
        assert response.status_code == 200
        assert response.json()["id"] == first_id

    def test_unknown_id_returns_404_problem(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        url: str,
        filter_name: str,
        filter_value: str,
        total: int,
        filtered: int,
    ) -> None:
        response = client.get(f"{url}/999999", headers=auth_headers)
        assert response.status_code == 404
        body = response.json()
        assert body["status"] == 404
        assert body["title"] == "Not Found"
        assert body["instance"] == f"{url}/999999"

    @pytest.mark.parametrize("bad_id", ["0", "-1", "abc"])
    def test_invalid_id_is_rejected(
        self,
        client: TestClient,
        auth_headers: dict[str, str],
        bad_id: str,
        url: str,
        filter_name: str,
        filter_value: str,
        total: int,
        filtered: int,
    ) -> None:
        assert client.get(f"{url}/{bad_id}", headers=auth_headers).status_code == 422


def test_unicode_round_trip(client: TestClient, auth_headers: dict[str, str]) -> None:
    body = client.get("/api/v1/customers", params={"country": "Perú"}, headers=auth_headers).json()
    assert body["items"][0]["last_name"] == "González"
