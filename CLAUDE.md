# CLAUDE.md

API REST de portfolio: catálogo de clientes y productos sobre SQL Server, con FastAPI,
SQLAlchemy 2.x, Alembic y OAuth2 + JWT. Solo lectura por ahora (sin endpoints de escritura).

## Stack
Python 3.12+ · FastAPI · Uvicorn · SQLAlchemy 2.1 (ORM **síncrono**) · pyodbc + ODBC Driver 18 ·
SQL Server 2022 · Alembic · Pydantic v2 + pydantic-settings · PyJWT · pwdlib (Argon2) ·
pytest · Ruff · mypy strict · uv · GitHub Actions. Detalle: `docs/technology-stack.md`.

## Estructura y responsabilidades
Flujo de dependencias en un solo sentido: `api → services → repositories → models/db`.

| Ruta | Responsabilidad |
|---|---|
| `app/main.py` | `create_app()`: middleware, handlers de error, routers. Sin efectos sobre la BD al importar |
| `app/core/config.py` | `Settings` tipada (env/.env). Único sitio que lee configuración |
| `app/core/security.py` | Hash Argon2, crear/decodificar JWT |
| `app/core/exceptions.py` | Errores de dominio (`NotFoundError`, `AuthenticationError`), sin HTTP |
| `app/core/logging.py` | Logging con `request_id` (ContextVar) |
| `app/db/` | `Base` con naming convention, engine/pool (`get_engine`), `get_db` |
| `app/models/` | Modelos SQLAlchemy (`Mapped[...]`). Importar el paquete registra todos en `Base.metadata` |
| `app/schemas/` | Contratos Pydantic: `*Read`, `*Query` (query params), `Page[T]`, `ProblemDetail` |
| `app/repositories/` | Consultas `select()`; `paginate()` común. No lanzan errores HTTP |
| `app/services/` | Casos de uso; lanzan errores de dominio |
| `app/api/deps.py` | Cableado de dependencias (`SessionDep`, `CurrentUser`, `*ServiceDep`) |
| `app/api/errors.py` | Todo error → RFC 9457 `application/problem+json` |
| `app/api/v1/endpoints/` | Routers finos: validar, delegar al service, devolver |
| `migrations/` | Alembic. **Única fuente de verdad del esquema** |
| `scripts/` | `create_database`, `seed` (datos de ejemplo; se niega en production) |
| `tests/unit` · `tests/integration` | Sin BD (fakes) · HTTP + BD migrada con Alembic |

## Comandos
```bash
uv sync                                    # instalar
uv run uvicorn app.main:app --reload       # servidor (requiere .env, ver .env.example)
uv run alembic upgrade head                # migrar
uv run alembic revision --autogenerate -m "..."   # nueva migración (revisarla siempre a mano)
uv run python -m scripts.seed              # datos de ejemplo
uv run pytest --cov                        # tests (SQLite temporal por defecto)
uv run ruff check . && uv run ruff format --check . && uv run mypy app scripts tests
docker compose up -d --wait                # SQL Server local
```
Tests contra SQL Server: `TEST_DATABASE_URL=mssql+pyodbc://...` (lo hace la CI).
Antes de dar una tarea por terminada: ruff, mypy y pytest en verde (cobertura mínima 90 %).

## Convenciones
- Código, identificadores, mensajes de API y commits en **inglés**; documentación en **español**.
- Endpoints `def` (no `async def`): la sesión de SQLAlchemy/pyodbc es bloqueante y FastAPI
  ejecuta `def` en un threadpool. Solo usar `async def` si todo lo que se espera es async.
- SQLAlchemy 2.0 style (`select()`, `session.get()`, `session.scalars()`); nunca `session.query()`.
- Tipado completo; mypy strict sin `type: ignore` salvo justificado.
- Recursos REST en plural, filtros como query params, `GET /{id}` devuelve objeto o 404.
- Listados siempre paginados con `ORDER BY` estable (SQL Server lo exige para OFFSET).
- Cada cambio de modelo va acompañado de una migración Alembic; el test
  `test_models_and_migrations_are_in_sync` falla si se olvida.

## Reglas de seguridad (no negociables)
- Ningún secreto en el código ni en git: todo vía `Settings`/`.env` (`.env` está en `.gitignore`).
- Contraseñas solo como hash Argon2 (`hash_password`); jamás texto plano ni en logs.
- Todo router de datos declara `dependencies=[Depends(get_current_user)]`.
- `get_current_user` revalida en cada petición que el usuario exista y esté activo.
- Los errores de login son indistinguibles (email desconocido / clave errónea / inactivo).
- Los esquemas de respuesta nunca incluyen `hashed_password`; los 500 nunca exponen trazas.

## Decisiones de arquitectura
Registradas como ADR en `docs/architecture-decisions.md` (ORM síncrono + threadpool,
Alembic como fuente de verdad, PyJWT + pwdlib, problem+json, capas, etc.).
Añadir un ADR nuevo para cada decisión relevante.

## Roadmap
Hitos 1–3 (correcciones, arquitectura por capas, testing + CI) **implementados**.
Pendientes: 4 rendimiento + Redis y CRUD de escritura, 5 seguridad avanzada (refresh tokens,
RBAC, rate limiting), 6 Docker de la app, observabilidad y despliegue.
Ver `docs/improvement-roadmap.md`. No documentar lo pendiente como si existiera.

## Mantenimiento del conocimiento
Al implementar algo: actualizar los `docs/` afectados, este archivo si cambian reglas o
arquitectura global, las skills de `.claude/skills/` si surge un procedimiento reutilizable,
y añadir un ADR si hubo una decisión. Evitar documentación duplicada u obsoleta.
