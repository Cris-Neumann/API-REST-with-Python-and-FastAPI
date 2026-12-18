# Decisiones de arquitectura (ADR)

Formato breve: contexto → decisión → consecuencias. Estados: *Aceptada*, *Propuesta*,
*Sustituida*. Añadir al final; no reescribir ADRs aceptados, sustituirlos con uno nuevo.

## ADR-001 · FastAPI como framework — Aceptada (heredada)
**Contexto:** API JSON con validación y documentación. **Decisión:** FastAPI.
**Consecuencias:** OpenAPI/Swagger automáticos, dependencias inyectables y tipado de punta a punta.

## ADR-002 · SQL Server mediante pyodbc — Aceptada (heredada)
**Contexto:** los datos viven en SQL Server. **Decisión:** dialecto `mssql+pyodbc` con ODBC Driver 18.
**Consecuencias:** hace falta el driver ODBC del sistema; la URL se construye con `URL.create`;
texto Unicode como `NVARCHAR`; `OFFSET` exige `ORDER BY`.

## ADR-003 · ORM síncrono + endpoints `def` — Aceptada
**Contexto:** pyodbc es bloqueante; el original usaba `async def` y bloqueaba el event loop.
**Decisión:** sesión síncrona y endpoints `def`, que FastAPI ejecuta en su threadpool.
**Alternativas descartadas:** `mssql+aioodbc` (menos madura, más complejidad sin necesidad medida).
**Consecuencias:** concurrencia limitada por el threadpool (40 hilos por defecto) y el pool de
conexiones (5+10); suficiente para la carga esperada. Revisar si un benchmark lo contradice.

## ADR-004 · OAuth2 password flow + JWT de acceso HS256 — Aceptada (heredada, endurecida)
**Decisión:** tokens de 15 min con `sub` = id de usuario, `type`, `iss`, `aud`, `iat`, `nbf`, `exp`;
algoritmo fijado al verificar; secreto obligatorio desde el entorno. El usuario se revalida en
cada petición (existe y está activo).
**Consecuencias:** desactivar un usuario corta su acceso al instante, a cambio de una consulta por
PK por petición. Sin refresh tokens todavía (ADR-010, propuesta).

## ADR-005 · PyJWT y pwdlib (Argon2) — Aceptada
**Contexto:** python-jose y passlib están poco o nada mantenidos. **Decisión:** PyJWT y
pwdlib con `PasswordHash.recommended()` (Argon2id). **Consecuencias:** las contraseñas del
original (texto plano) no son compatibles; se regeneran con `scripts/seed.py`.

## ADR-006 · Alembic como única fuente de verdad del esquema — Aceptada
**Contexto:** el original tenía `create_all` al importar y scripts SQL, que divergían.
**Decisión:** solo Alembic crea y altera tablas; naming convention para nombres de restricción
deterministas. Un test compara modelos y migraciones.
**Consecuencias:** cada cambio de modelo requiere una revisión de migración.

## ADR-007 · Arquitectura por capas (api → services → repositories) — Aceptada
**Decisión:** routers finos, services con reglas y errores de dominio, repositories con SQL.
**Consecuencias:** más archivos para un dominio pequeño, a cambio de tests unitarios sin BD y un
punto claro para la caché. Services finos hoy; se evita crear abstracciones genéricas sin uso.

## ADR-008 · Errores RFC 9457 (problem+json) — Aceptada
**Decisión:** todo error (incluidos 401, 404, 422, 503 y 500) usa el mismo cuerpo con `request_id`.
Los 500 se generan en el middleware para conservar el request id. Nunca se exponen trazas.

## ADR-009 · Versionado por prefijo `/api/v1` — Aceptada
**Consecuencias:** cambios incompatibles futuros irán a `/api/v2` sin romper clientes.
Los health checks quedan fuera del versionado.

## ADR-010 · Refresh tokens con revocación en Redis — Propuesta (Hito 5)
## ADR-011 · Caché cache-aside con Redis, fail-open — Propuesta (Hito 4)
Ver [improvement-roadmap.md](improvement-roadmap.md).
