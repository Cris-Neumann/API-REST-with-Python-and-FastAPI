---
name: api-testing
description: Escribir y ejecutar los tests pytest de esta API - fixtures con SQLite temporal, TestClient, tokens de prueba, dependency_overrides y Redis falso con fakeredis. Usar al añadir tests, investigar un test que falla o cambiar los datos de prueba.
---

# Tests

## Cómo arranca la suite

- `tests/conftest.py` define las variables de entorno **antes** de importar la app
  (`app/config.py` las lee al importarse): SQLite temporal, clave JWT de prueba y `REDIS_URL`
  vacío (caché desactivada).
- El fixture `database` (automático) crea las tablas y carga 3 clientes, 2 productos y 2 usuarios
  (`admin@example.com` activo, `disabled@example.com` inactivo, contraseña `PASSWORD`).
- `client` es un `TestClient`; `auth_headers` es la cabecera con un token del admin.

| Archivo | Qué prueba |
|---|---|
| `test_auth.py` | Hash, login, rutas protegidas, tokens inválidos o caducados, usuario desactivado |
| `test_api.py` | Listados, filtros, paginación, 404, 422, `/health` |
| `test_cache.py` | HIT/MISS, TTL y que la API siga funcionando con Redis caído |

## Comandos

```bash
pytest -v                 # todo
pytest tests/test_cache.py
pytest -k pagination -x   # filtrar por nombre y parar en el primer fallo
```

## Patrones

**Activar Redis en un test:** usar el fixture `fake_redis` de `test_cache.py`, que reemplaza
`cache.client` por `fakeredis.FakeRedis(decode_responses=True)`.

**Simular un fallo:** `app.dependency_overrides[get_db] = lambda: SesionRota()` y en `finally`
`app.dependency_overrides.clear()`. Para Redis: `monkeypatch.setattr(cache, "client", RedisRoto())`.

**Tests que cambian datos:** los datos se comparten en toda la sesión, así que hay que dejarlos
como estaban (`try/finally`, ver `test_token_stops_working_when_user_is_deactivated`).

## Qué probar en cada ruta nueva

Caso correcto, 401 sin token, 422 con parámetros malos, 404 con un id inexistente y,
si es un listado cacheado, MISS seguido de HIT.

## Limitación

Los tests usan SQLite, no SQL Server: algunas diferencias (mayúsculas en comparaciones, tipos)
no se detectan. Escribir tests que no dependan de esas diferencias.
