"""Caché con Redis (opcional).

Idea: la primera vez que alguien pide una lista, se consulta SQL Server y la respuesta se
guarda en Redis durante CACHE_TTL_SECONDS segundos. Las siguientes veces se responde desde
Redis, que está en memoria y es mucho más rápido. Pasado ese tiempo la copia caduca sola,
así nunca se sirven datos viejos durante más de ese tiempo.

Si Redis no está configurado o se cae, la API sigue funcionando: simplemente consulta la BD.
"""

import json
import logging
from typing import Any

import redis

from app.config import settings

logger = logging.getLogger(__name__)

client: redis.Redis | None = None
if settings.redis_url:
    # Timeouts cortos: si Redis tarda, es mejor ir a la BD que hacer esperar al usuario.
    client = redis.Redis.from_url(
        settings.redis_url,
        socket_timeout=0.3,
        socket_connect_timeout=0.3,
        decode_responses=True,
    )


def read(key: str) -> Any | None:
    """Devuelve el valor guardado, o None si no existe, caducó o Redis no está disponible."""
    if client is None:
        return None
    try:
        raw = client.get(key)
    except redis.RedisError:
        logger.warning("Redis unavailable, reading from the database")
        return None
    return json.loads(raw) if raw else None


def save(key: str, value: Any) -> None:
    """Guarda un valor con caducidad (TTL). Si Redis falla, no pasa nada."""
    if client is None:
        return
    try:
        client.set(key, json.dumps(value), ex=settings.cache_ttl_seconds)
    except redis.RedisError:
        logger.warning("Redis unavailable, response not cached")
