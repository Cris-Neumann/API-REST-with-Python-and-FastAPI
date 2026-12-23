# Decisiones de arquitectura (ADR)

Cada decisión: contexto → decisión → consecuencias. Estados: *Aceptada*, *Propuesta*,
*Sustituida*. Las decisiones nuevas se añaden al final; las antiguas no se reescriben.

## ADR-001 · FastAPI — Aceptada (heredada)
Validación, documentación automática y dependencias inyectables.

## ADR-002 · SQL Server con pyodbc — Aceptada (heredada)
Requiere ODBC Driver 18. Texto con acentos en `NVARCHAR`; `OFFSET` exige `ORDER BY`.

## ADR-003 · SQLAlchemy síncrono y rutas `def` — Aceptada
pyodbc bloquea; las rutas `def` se ejecutan en el threadpool de FastAPI y no frenan el servidor.
Descartado el modo async: más complejo y sin necesidad demostrada.

## ADR-004 · Login OAuth2 con JWT — Aceptada (heredada, corregida)
Token HS256 con `sub` (id del usuario) y `exp` (15 min), firmado con `JWT_SECRET_KEY` del entorno.
En cada petición se vuelve a comprobar que el usuario existe y está activo.

## ADR-005 · PyJWT y pwdlib (Argon2) — Aceptada
Sustituyen a python-jose y passlib, poco o nada mantenidos.

## ADR-006 · Alembic como fuente del esquema — Sustituida por ADR-012
## ADR-007 · Capas api/services/repositories — Sustituida por ADR-012
## ADR-008 · Errores RFC 9457 (problem+json) — Sustituida por ADR-012

## ADR-009 · Prefijo `/api/v1` — Aceptada
Permite publicar cambios incompatibles en `/api/v2` sin romper a los clientes actuales.

## ADR-010 · Refresh tokens — Propuesta
Pendiente; ver roadmap.

## ADR-011 · Caché Redis para listados — Aceptada
**Decisión:** cache-aside en las rutas de listado, TTL de 60 s, claves por filtro y página,
cabecera `X-Cache`. Redis es opcional: si no está o falla (timeout 0,3 s), se consulta la BD.
**Consecuencias:** los listados pueden tener hasta 60 s de antigüedad. Como no hay escrituras,
no hace falta invalidar. Con el volumen actual el beneficio de velocidad es pequeño: el valor
está en aprender y mostrar el patrón.

## ADR-012 · Simplificación de la estructura — Aceptada
**Contexto:** la versión 1.0 (capas, Alembic, mypy estricto, problem+json, request id, uv) era
difícil de seguir para su autor, que está aprendiendo APIs.
**Decisión:** estructura plana (`config`, `database`, `models`, `schemas`, `security`, `cache`,
`routers`), consultas dentro de las rutas, tablas creadas por `scripts/setup_db.py`, errores
estándar de FastAPI, pip + `requirements.txt`, Ruff + pytest.
**Consecuencias:** mucho menos código (unas 470 líneas en `app/`) y fácil de leer. Se pierden las
migraciones, el request id y la verificación estricta de tipos, que se pueden reincorporar
cuando aporten valor (roadmap). La versión 1.0 queda en el historial de git (commit `1c6005d`).
