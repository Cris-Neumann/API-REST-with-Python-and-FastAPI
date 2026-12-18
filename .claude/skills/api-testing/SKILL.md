---
name: api-testing
description: Write and run pytest tests for this FastAPI project - unit tests with fake repositories, integration tests through TestClient against a migrated database, dependency overrides, coverage, and running the suite against SQL Server. Use when adding tests, debugging failing tests, or changing test fixtures.
---

# API testing

## Layout and how the suite boots

- `tests/conftest.py` sets env vars (`ENVIRONMENT=test`, `JWT_SECRET_KEY`, `CORS_ORIGINS`,
  `DATABASE_URL`) **before** anything imports `app`, because settings are read at import time.
  `DATABASE_URL` = `TEST_DATABASE_URL` if set, else a temporary SQLite file.
- `tests/unit/`: no database, no HTTP. Services get fake repositories
  (see `FakeUserRepository` in `test_services.py`).
- `tests/integration/`: auto-marked `integration`. The session fixture `database` runs
  `alembic upgrade head`, seeds once, and runs `alembic downgrade base` at the end.
  Fixtures: `client` (TestClient), `auth_headers` (admin bearer token), `db_session`.
- Seed users: `ADMIN_EMAIL` (active superuser) and `DISABLED_EMAIL` (inactive), password `PASSWORD`,
  all importable from `tests.integration.conftest`.

## Commands

```bash
uv run pytest                          # everything (SQLite)
uv run pytest tests/unit               # fast, no DB
uv run pytest -m integration           # only integration
uv run pytest --cov                    # with coverage (fails under 90 %)
uv run pytest -k catalog -x -vv        # focus + stop at first failure
TEST_DATABASE_URL="mssql+pyodbc://sa:<pwd>@localhost:1433/api_test?driver=ODBC+Driver+18+for+SQL+Server&TrustServerCertificate=yes" \
  uv run pytest -m integration          # against SQL Server (create the DB first: scripts.create_database)
```

## Patterns

**Override a dependency** (always clean up; use the `override` fixture in `test_platform.py`):
```python
override[get_customer_service] = lambda: FakeService()
```

**Simulate a database outage:** override `get_db` with an object whose `execute` raises
`sqlalchemy.exc.OperationalError` → expect 503 problem+json.

**Shared contracts:** `tests/integration/test_catalog.py` parametrises one test class over
customers and products. A new resource with the same contract only needs a new `RESOURCES` entry.

**Tests that mutate data:** the seed is shared by the whole session, so restore what you change
in a `try/finally` (see `test_token_stops_working_when_user_is_deactivated`) or create
dedicated rows. Prefer unit tests with fakes for write logic.

## What every endpoint change should test

- Happy path and response shape.
- 401 without token (add to `test_protected_routes_require_a_token`).
- 422 for invalid params; 404 problem+json for missing ids.
- Pagination/filter semantics if it lists data.
- Error bodies use `application/problem+json`.

## Caveats

- SQLite differs from SQL Server (collation/case sensitivity, types, `OFFSET` compilation).
  The CI `sqlserver` job is the real check; keep tests dialect-neutral.
- Do not import `app` in `tests/conftest.py` before the env vars are set.
- Hashing with Argon2 is deliberately slow; hash once in fixtures, not per test.
