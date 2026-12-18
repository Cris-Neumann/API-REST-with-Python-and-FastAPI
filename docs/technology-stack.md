# Stack tecnológico

Versiones mínimas en `pyproject.toml`; versiones exactas fijadas en `uv.lock`
(las indicadas abajo son las resueltas en diciembre de 2026).

## Runtime

| Paquete | Versión | Para qué | Por qué este |
|---|---|---|---|
| fastapi | 0.168 | Framework HTTP, validación, OpenAPI | Tipado nativo, dependencias, docs automáticas |
| uvicorn[standard] | 0.56 | Servidor ASGI | Estándar de facto para FastAPI |
| sqlalchemy | 2.1 | ORM y construcción de SQL | API 2.0 tipada (`Mapped`, `select`) |
| pyodbc | 5.x | Driver DB-API para SQL Server | El dialecto `mssql+pyodbc` es el más maduro |
| alembic | 1.20 | Migraciones versionadas | Del mismo autor que SQLAlchemy; autogenerate |
| pydantic | 2.14 | Esquemas de entrada/salida | Validación rápida (núcleo en Rust) |
| pydantic-settings | 2.16 | Configuración desde env/.env | Validación tipada al arrancar |
| pyjwt | 2.15 | Firmar/verificar JWT | Mantenido; sustituye a python-jose (CVE-2024-33663/33664) |
| pwdlib[argon2] | 0.4 | Hash de contraseñas | Argon2id; sustituye a passlib (sin mantenimiento) |
| python-multipart | — | Formularios (`OAuth2PasswordRequestForm`) | Requerido por FastAPI para forms |

**Sistema:** ODBC Driver 18 for SQL Server. **Base de datos:** SQL Server 2022
(Developer en Docker para local y CI). SQLite se usa solo en los tests locales.

## Desarrollo

| Paquete | Para qué |
|---|---|
| pytest, pytest-cov | Tests y cobertura (mínimo 90 %) |
| httpx2 | Cliente HTTP de `TestClient` (Starlette ≥ 1.x lo prefiere a httpx) |
| ruff | Lint + formato (reglas E, W, F, I, B, UP, N, S, SIM, RUF, C4, PT) |
| mypy (+ plugin pydantic) | Tipado estricto |
| pre-commit | Hooks locales (ruff, mypy) |

## Herramientas

- **uv:** gestión de Python, entorno virtual y lockfile (`uv sync --locked` en CI).
- **Docker Compose:** SQL Server local (`docker-compose.yml`).
- **GitHub Actions:** `.github/workflows/ci.yml` (calidad + tests SQLite, y tests contra SQL Server).

## Retirado del proyecto original

| Antes | Motivo |
|---|---|
| `requirements.txt` sin versiones | Incompleto (faltaba pyodbc, passlib, jose, bcrypt) y no reproducible |
| python-jose | Mantenimiento irregular y CVEs históricos |
| passlib + bcrypt | passlib sin mantenimiento; Argon2 es la recomendación actual (OWASP) |
| python-dotenv | No se usaba; pydantic-settings lee `.env` |
| `sql_scripts/*.sql` | Sustituidos por Alembic (esquema) y `scripts/seed.py` (datos) |
