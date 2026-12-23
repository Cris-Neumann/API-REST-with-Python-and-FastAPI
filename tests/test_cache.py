"""Tests de la caché Redis, usando fakeredis (un Redis falso en memoria)."""

import fakeredis
import pytest
import redis

from app import cache


@pytest.fixture
def fake_redis(monkeypatch):
    fake = fakeredis.FakeRedis(decode_responses=True)
    monkeypatch.setattr(cache, "client", fake)
    return fake


def test_first_request_is_miss_then_hit(client, auth_headers, fake_redis):
    first = client.get("/api/v1/customers", params={"country": "Chile"}, headers=auth_headers)
    second = client.get("/api/v1/customers", params={"country": "Chile"}, headers=auth_headers)
    assert first.headers["X-Cache"] == "MISS"
    assert second.headers["X-Cache"] == "HIT"
    assert first.json() == second.json()


def test_cached_value_expires(client, auth_headers, fake_redis):
    client.get("/api/v1/products", headers=auth_headers)
    key = "products:list:None:50:0"
    assert 0 < fake_redis.ttl(key) <= 60  # tiene caducidad (TTL)


def test_api_still_works_when_redis_is_down(client, auth_headers, monkeypatch):
    class BrokenRedis:
        def get(self, *args):
            raise redis.ConnectionError("down")

        def set(self, *args, **kwargs):
            raise redis.ConnectionError("down")

    monkeypatch.setattr(cache, "client", BrokenRedis())
    response = client.get("/api/v1/customers", headers=auth_headers)
    assert response.status_code == 200
    assert response.headers["X-Cache"] == "MISS"


def test_cache_disabled_without_redis_url(client, auth_headers):
    # En los tests REDIS_URL está vacío, así que cada petición va a la base de datos.
    response = client.get("/api/v1/customers", headers=auth_headers)
    assert response.headers["X-Cache"] == "MISS"
