---
name: database-engineering
description: SQLAlchemy 2.x models and queries, Alembic migrations, and SQL Server specifics (pyodbc, ODBC Driver 18, NVARCHAR, OFFSET/FETCH, connection pool) for this project. Use when changing models, writing queries, creating or reviewing migrations, tuning the pool, or debugging database connectivity.
---

# Database engineering

## Change the schema (always through Alembic)

1. Edit/create the model in `app/models/` (export new models in `app/models/__init__.py`).
2. Generate: `uv run alembic revision --autogenerate -m "add orders table"`.
   Autogenerate needs a reachable, migrated database; with no SQL Server at hand use
   `DATABASE_URL=sqlite:///./tmp.db` and run `uv run alembic upgrade head` first.
3. **Review the file by hand**: autogenerate misses CHECK constraints, server defaults, renames
   (it emits drop+add, losing data) and data migrations.
4. Constraint names must come from `op.f(...)`/the naming convention in `app/db/base.py`.
5. Write a working `downgrade()`.
6. Check SQL Server DDL offline: `uv run alembic upgrade head --sql` (with `DB_*` settings, no
   `DATABASE_URL`) and read the T-SQL.
7. Run tests: they upgrade to head, downgrade to base, and `test_models_and_migrations_are_in_sync`
   fails if models and migrations differ.

Never call `Base.metadata.create_all()` in application code.

## Model conventions

- `Mapped[...]` + `mapped_column(...)`; nullability comes from the annotation (`Mapped[str | None]`).
- Human text (names, places) → `Unicode(n)` (= `NVARCHAR`), otherwise accents break on SQL Server
  collations. ASCII identifiers/emails → `String(n)` (`VARCHAR`). Always give a length.
- Index the columns used in `WHERE` filters (`index=True`); unique business keys `unique=True`.
- Range rules as `CheckConstraint(..., name="short_name")`.
- Money: current tables use whole-unit `int` (CLP). Use `Numeric(12, 2)` for currencies with cents.

## Query conventions (SQLAlchemy 2.0 style)

- By PK: `session.get(Model, id)`. One row: `session.scalar(select(...).where(...))`.
  Many: `session.scalars(stmt).all()`. Never `session.query(...)`.
- Lists go through `app/repositories/base.py::paginate`, which issues a `COUNT(*)` on the
  filtered subquery plus the page query with `ORDER BY`. SQL Server ≥ 2012 compiles
  `.limit().offset()` to `OFFSET ... FETCH`, and **requires** an `ORDER BY` for it.
- Relationships (future): choose `selectinload` for collections to avoid N+1 queries.
- String equality honours the column collation: case-insensitive on SQL Server's default
  collation, case-sensitive on SQLite. Do not rely on either in tests.
- Inspect generated SQL: `print(stmt.compile(dialect=mssql.dialect()))`, or `echo=True` on the engine
  temporarily.

## Connection and pool

- URL built in `Settings.sqlalchemy_database_url` with `URL.create` (escapes special characters).
  No `DB_USER` → integrated Windows auth. `DATABASE_URL` overrides everything.
- `app/db/session.py`: `pool_pre_ping=True`, `pool_size` 5, `max_overflow` 10,
  `pool_recycle` 1800 s (configurable via `DB_POOL_*`). Max concurrent DB work ≈ pool size +
  overflow, also bounded by FastAPI's threadpool (40).
- `TrustServerCertificate=yes` only for local/CI self-signed certificates; production should
  validate the certificate (`DB_TRUST_SERVER_CERTIFICATE=false`).

## Local SQL Server

```bash
docker compose up -d --wait                 # needs MSSQL_SA_PASSWORD in .env
uv run python -m scripts.create_database    # CREATE DATABASE if missing (connects to master)
uv run alembic upgrade head && uv run python -m scripts.seed
```

Troubleshooting: `IM002` → the ODBC driver name in `DB_DRIVER` is not installed;
`SSL Provider ... certificate chain` → set `DB_TRUST_SERVER_CERTIFICATE=true` locally;
`Login failed` → wrong credentials or SQL auth disabled on the server.
