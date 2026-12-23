# CLAUDE.md

API REST de portfolio: clientes y productos sobre SQL Server con FastAPI, login JWT y caché
Redis opcional. Solo lectura (sin endpoints de escritura). **El usuario está aprendiendo APIs:
prioridad absoluta a la simplicidad y a explicar los cambios en lenguaje sencillo.**

## Stack
Python 3.12+ · FastAPI · Uvicorn · SQLAlchemy 2.1 (síncrono) · pyodbc + ODBC Driver 18 ·
SQL Server · Pydantic v2 + pydantic-settings · PyJWT · pwdlib (Argon2) · redis-py ·
pytest + fakeredis · Ruff · pip + requirements.txt · GitHub Actions.

## Estructura (plana a propósito)
| Archivo | Responsabilidad |
|---|---|
| `app/main.py` | Crea `app`, incluye routers con prefijo `/api/v1`, `/health` |
| `app/config.py` | `settings` (pydantic-settings, lee `.env`). Único sitio que lee configuración |
| `app/database.py` | `engine`, `SessionLocal`, `Base`, `get_db`/`DbSession`, `paginate()` |
| `app/models.py` | Tablas SQLAlchemy: `Customer`, `Product`, `User` |
| `app/schemas.py` | Respuestas Pydantic: `CustomerOut`, `ProductOut`, `UserOut`, `Token`, `Page[T]` |
| `app/security.py` | Hash Argon2, `create_access_token`, `get_current_user`/`CurrentUser` |
| `app/cache.py` | `read`/`save` en Redis con TTL; fallos de Redis no rompen la API |
| `app/routers/*.py` | Rutas: validan parámetros, consultan con `select()`, usan la caché |
| `scripts/setup_db.py` | Crea BD (SQL Server), tablas (`create_all`) y datos de ejemplo |
| `tests/` | `conftest.py` (SQLite temporal + datos), `test_auth`, `test_api`, `test_cache` |

No hay capas services/repositories ni Alembic: se quitaron a propósito (ADR-012). No
reintroducirlas sin que el usuario lo pida.

## Comandos
```bash
pip install -r requirements-dev.txt
python -m scripts.setup_db            # tablas + datos de ejemplo
uvicorn app.main:app --reload
pytest -v
ruff check . && ruff format --check .
docker compose up -d                  # SQL Server + Redis locales
```
Antes de terminar una tarea: `ruff check .`, `ruff format --check .` y `pytest` en verde.

## Convenciones
- Identificadores, mensajes de la API y commits en inglés; **comentarios, docstrings y
  documentación en español**, escritos para alguien que está aprendiendo.
- Rutas `def` (no `async def`): pyodbc es bloqueante y FastAPI ejecuta `def` en un threadpool.
- SQLAlchemy 2.0: `select()`, `db.get()`, `db.scalar(s)()`; nunca `db.query()`.
- Listados siempre con `paginate()` (`ORDER BY` estable, SQL Server lo exige) y `Page[...]`.
- `GET /{id}` devuelve objeto o 404 (`HTTPException`). Parámetros acotados con `Query`/`Path`.
- Clave de caché: `"<recurso>:list:<filtro>:<limit>:<offset>"`; cabecera `X-Cache: HIT|MISS`.
- Cambiar un modelo = cambiar la tabla. Sin migraciones: en local se recrea la BD.
- Preferir código explícito y repetido antes que abstracciones difíciles de seguir.

## Reglas de seguridad (no negociables)
- Ningún secreto en código ni en git: todo vía `.env` (está en `.gitignore`).
- Contraseñas solo como hash (`hash_password`); nunca texto plano ni en logs.
- Todo router de datos declara `dependencies=[Depends(get_current_user)]`.
- `get_current_user` comprueba en cada petición que el usuario exista y esté activo.
- Login fallido: mismo mensaje para email desconocido, clave errónea o usuario inactivo.
- Los esquemas de respuesta nunca incluyen `hashed_password`.
- La caché solo guarda respuestas de rutas ya protegidas por login; las claves no
  dependen del usuario porque todos los usuarios ven los mismos datos.

## Documentación
`docs/` (arquitectura, auditoría, roadmap, stack, ADRs) y skills en `.claude/skills/`.
Al cambiar algo: actualizar el doc afectado, este archivo si cambian reglas o estructura,
la skill si cambia un procedimiento, y añadir un ADR si hubo una decisión. No documentar
lo pendiente como si existiera.
