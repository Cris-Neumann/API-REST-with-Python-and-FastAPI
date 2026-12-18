<h1 align="center">Customers & Products API</h1>

<p align="center">
API REST con <b>FastAPI</b>, <b>SQLAlchemy 2.x</b> y <b>SQL Server</b>, protegida con <b>OAuth2 + JWT</b>,
con migraciones <b>Alembic</b>, arquitectura por capas, tests automatizados y CI.
</p>

## Índice

- [Qué hace](#qué-hace)
- [Stack](#stack)
- [Arquitectura](#arquitectura)
- [Puesta en marcha](#puesta-en-marcha)
- [Uso de la API](#uso-de-la-api)
- [Tests y calidad](#tests-y-calidad)
- [Documentación técnica](#documentación-técnica)

## Qué hace

Expone un catálogo de **clientes** y **productos** almacenado en SQL Server:

- Autenticación con el flujo OAuth2 *password* y tokens JWT firmados (HS256) de corta duración.
- Todos los endpoints de datos exigen un token válido de un usuario **activo**.
- Listados **paginados** con filtros (`country`, `origin_country`) y búsqueda por id con `404` real.
- Errores uniformes en formato **RFC 9457** (`application/problem+json`) sin filtrar detalles internos.
- `X-Request-ID` en cada respuesta y en cada línea de log (trazabilidad).
- Health checks `/health/live` y `/health/ready` (comprueba la base de datos).

## Stack

| Área | Tecnología |
|---|---|
| Framework | FastAPI + Uvicorn |
| Datos | SQLAlchemy 2.x (ORM, síncrono) · pyodbc · ODBC Driver 18 · SQL Server 2022 |
| Migraciones | Alembic |
| Validación / configuración | Pydantic v2 · pydantic-settings |
| Seguridad | PyJWT · pwdlib (Argon2) |
| Calidad | pytest · pytest-cov · Ruff · mypy (strict) · pre-commit |
| Entorno | uv (`pyproject.toml` + `uv.lock`) · Docker Compose · GitHub Actions |

Detalle y justificación en [docs/technology-stack.md](docs/technology-stack.md).

## Arquitectura

```mermaid
flowchart LR
    C[Cliente] --> MW[Middleware: request id, CORS]
    MW --> R[Routers /api/v1]
    R --> D[Dependencias: JWT + sesión BD]
    R --> S[Services]
    S --> RP[Repositories]
    RP --> DB[(SQL Server)]
    AL[Alembic] --> DB
```

```
app/
  main.py            # create_app(): middleware, handlers de error, routers
  core/              # config, seguridad (JWT/Argon2), logging, errores de dominio
  db/                # Base declarativa, engine + pool, sesión por petición
  models/            # Modelos SQLAlchemy (Customer, Product, User)
  schemas/           # Contratos Pydantic (lectura, query params, paginación, errores)
  repositories/      # Acceso a datos (SQLAlchemy 2.0 select)
  services/          # Casos de uso (login, catálogo)
  api/               # deps, errores, middleware, health, v1/endpoints
migrations/          # Alembic
scripts/             # create_database, seed (datos de ejemplo)
tests/               # unit/ (sin BD) e integration/ (HTTP + BD real)
```

Más detalle en [docs/architecture.md](docs/architecture.md).

## Puesta en marcha

**Requisitos:** Python 3.12+, [uv](https://docs.astral.sh/uv/),
[ODBC Driver 18 for SQL Server](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server)
y un SQL Server (el de Docker Compose sirve).

```bash
# 1. Dependencias
uv sync

# 2. Configuración
cp .env.example .env        # y edita JWT_SECRET_KEY, contraseñas, etc.
python -c "import secrets; print(secrets.token_hex(32))"   # genera un JWT_SECRET_KEY

# 3. Base de datos (SQL Server local en Docker)
docker compose up -d --wait
uv run python -m scripts.create_database
uv run alembic upgrade head
uv run python -m scripts.seed           # datos de ejemplo (no se ejecuta en production)

# 4. Servidor
uv run uvicorn app.main:app --reload
```

Documentación interactiva: <http://127.0.0.1:8000/docs> (botón **Authorize** para obtener el token).

> Sin Docker: define `DATABASE_URL=sqlite:///./local.db` en `.env` para probar con SQLite.
> Con SQL Server en Windows y autenticación integrada, deja `DB_USER` vacío.

## Uso de la API

| Método | Ruta | Auth | Descripción |
|---|---|---|---|
| POST | `/api/v1/auth/token` | — | Obtiene un token (`username` = email, form-urlencoded) |
| GET | `/api/v1/auth/me` | ✅ | Usuario autenticado |
| GET | `/api/v1/customers?country=&limit=&offset=` | ✅ | Clientes paginados |
| GET | `/api/v1/customers/{id}` | ✅ | Cliente por id (`404` si no existe) |
| GET | `/api/v1/products?origin_country=&limit=&offset=` | ✅ | Productos paginados |
| GET | `/api/v1/products/{id}` | ✅ | Producto por id |
| GET | `/health/live` · `/health/ready` | — | Liveness / readiness |

```bash
TOKEN=$(curl -s -X POST localhost:8000/api/v1/auth/token \
  -d "username=admin@example.com&password=$SEED_USER_PASSWORD" | jq -r .access_token)

curl -s "localhost:8000/api/v1/customers?country=Chile&limit=2" -H "Authorization: Bearer $TOKEN"
```

```json
{"items": [{"id": 1, "national_id": "43986759", "first_name": "Juan", "last_name": "Perez",
            "age": 45, "country": "Chile", "monthly_income": 2300000}, "..."],
 "total": 4, "limit": 2, "offset": 0}
```

## Tests y calidad

```bash
uv run pytest --cov              # unitarios + integración (SQLite temporal, migrado con Alembic)
uv run ruff check . && uv run ruff format --check .
uv run mypy app scripts tests
uv run pre-commit install        # hooks locales opcionales
```

Para ejecutar la integración contra SQL Server, define `TEST_DATABASE_URL` (así lo hace la CI).

## Documentación técnica

- [Arquitectura](docs/architecture.md)
- [Auditoría técnica](docs/technical-audit.md)
- [Roadmap de mejoras](docs/improvement-roadmap.md)
- [Stack tecnológico](docs/technology-stack.md)
- [Decisiones de arquitectura (ADR)](docs/architecture-decisions.md)
