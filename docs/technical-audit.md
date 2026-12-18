# Auditoría técnica

Auditoría del código original (commit `04de830`, febrero 2024) y estado de cada hallazgo.
La evidencia se obtuvo ejecutando la versión original con `TestClient` sobre SQLite en memoria.

## Evidencia sobre el código original

| Prueba | Resultado |
|---|---|
| `pip install -r requirements.txt` + `import main` | `ModuleNotFoundError: pyodbc` |
| `GET /clientes/id_cliente=999` | `200 []` (el 404 era código muerto) |
| `GET /clientes` con un `nombre_cliente` NULL | `500` |
| `POST /token` con usuario `is_active=0` | `200`, token emitido |
| `GET /clientes/pais=Chile` con `Bearer basura` | `200`, autenticación ignorada |
| OpenAPI `securitySchemes` | ausente |

## Hallazgos y resolución

Prioridades: **C** crítica · **A** alta · **M** media · **B** baja.

| ID | Problema original | Resolución | Verificado por |
|---|---|---|---|
| C1 | JWT emitido pero nunca validado: datos públicos | `get_current_user` (PyJWT: firma, exp, iss, aud, type) en todos los routers de datos | `test_protected_routes_require_a_token`, `test_garbage_token_is_rejected` |
| C2 | Contraseñas en texto plano; `Hasher` re-hasheaba el valor guardado | Hash Argon2 (pwdlib); `verify(plain, hash)` | `test_hash_is_salted_and_verifiable` |
| C3 | `SECRET_KEY` en el código (repo público) | `JWT_SECRET_KEY` obligatoria vía entorno, ≥ 32 caracteres. **La clave antigua sigue en el historial de git: no reutilizarla** | `test_missing_jwt_secret_is_rejected` |
| C4 | `requirements.txt` incompleto y sin versiones | `pyproject.toml` + `uv.lock` | CI `uv sync --locked` |
| A1 | `async def` con sesión síncrona bloqueaba el event loop | Endpoints `def` (threadpool) | Revisión + ADR-003 |
| A2 | Login no comprobaba `is_active` | Rechazo en login y en cada petición | `test_login_rejections_share_one_response`, `test_token_stops_working_when_user_is_deactivated` |
| A3 | Nulabilidad SQL ≠ Pydantic → 500 | Columnas `NOT NULL` + esquemas alineados; una sola definición (Alembic) | `test_models_and_migrations_are_in_sync` |
| A4 | Búsqueda por id devolvía lista y nunca 404 | `GET /{id}` → objeto o 404 problem+json | `test_unknown_id_returns_404_problem` |
| A5 | `create_all` al importar; dos fuentes de esquema | Eliminado; Alembic es la única fuente | Tests migran con Alembic (upgrade/downgrade) |
| A6 | Conexión fija en el código, solo autenticación Windows | `Settings` + `URL.create`; usuario/contraseña o integrada | `test_sql_server_url_*` |
| M1 | Rutas `/clientes/pais={pais}` no REST | `/api/v1/customers?country=` | `test_filter` |
| M2 | Función `product_by_id` duplicada | Eliminado; Ruff (F811) lo detecta | `ruff check` en CI |
| M3 | `.offset(0)` inútil, `order_by` sin sentido, sin índices, API `Query` antigua | `select()`, `session.get()`, `ORDER BY id`, índices en filtros | `test_pages_do_not_overlap` |
| M4 | `datetime.utcnow()` obsoleto, token sin `iat/iss/aud` | `datetime.now(UTC)` + claims estándar | `test_token_contains_standard_claims` |
| M5 | Esquema `User` incluía `password_` | `UserRead` sin hash | `test_me_returns_current_user_without_password` |
| M6 | Sin logging ni manejo de errores | Logging con request id, handlers problem+json, 503 si la BD cae | `test_platform.py` |
| B1 | `get_db` podía lanzar `UnboundLocalError` | `with sessionmaker() as session` | — |
| B2 | Método sin `self`/`@staticmethod` | Funciones de módulo | — |
| B3 | Sin `USE`, sin `UNIQUE` en email/dni | Migración con `UNIQUE` en `email` y `national_id` + `CHECK` | migración 0001 |
| B4 | Nombres inconsistentes (`clientes` minúscula, `costumer`, dato `cierra`) | Nombres en inglés; dato corregido a `sierra` | `ruff` (N) |
| B5 | README engañoso | README reescrito | — |
| — | Sin tests, sin `.gitignore`, sin CI | 74 tests (99 % cobertura), `.gitignore`, GitHub Actions | CI |

## Cambios incompatibles (intencionados)

- Rutas nuevas bajo `/api/v1` y en inglés; respuestas de listados con envoltorio `Page`.
- Tablas renombradas (`customers`, `products`, `users`) y columnas en inglés. Una base creada con
  los antiguos `sql_scripts/` no se migra automáticamente: hay que recrearla con
  `alembic upgrade head` + `scripts.seed` (los datos eran de ejemplo).
- `dni` pasa a `national_id` de tipo texto (admite ceros a la izquierda y formatos como el RUT).

## Pendiente (no son defectos, son mejoras planificadas)

| Tema | Hito |
|---|---|
| Endpoints de escritura y uso real de `is_superuser` (RBAC) | 4 / 5 |
| Refresh tokens, revocación, rate limiting en `/auth/token` | 5 |
| Caché Redis | 4 |
| Dockerfile de la app, logs JSON, métricas Prometheus, despliegue | 6 |
| Tests contra SQL Server **en local** (hoy solo en CI) | requiere Docker en la máquina |
