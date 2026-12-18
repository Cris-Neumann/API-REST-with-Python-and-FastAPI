# Roadmap de mejoras

Orden elegido: primero corregir lo crítico, luego estructura, luego red de seguridad (tests + CI)
y solo después optimizar. La caché va después de los tests porque los errores de invalidación
solo se detectan con tests; la seguridad avanzada va después de Redis porque lo reutiliza.

| Hito | Estado |
|---|---|
| 1. Fundamentos y correcciones críticas | ✅ Hecho |
| 2. Arquitectura por capas, Alembic, `/api/v1` | ✅ Hecho |
| 3. Testing y CI | ✅ Hecho (la integración con SQL Server corre solo en CI) |
| 4. Rendimiento, CRUD de escritura y Redis | ⏳ Propuesto |
| 5. Seguridad avanzada | ⏳ Propuesto |
| 6. Docker de la app, observabilidad y despliegue | ⏳ Propuesto |

## Hechos (resumen)

- **Hito 1:** `pyproject.toml` + `uv.lock`, `Settings`, PyJWT + pwdlib/Argon2, autenticación
  en todos los endpoints de datos, rechazo de inactivos, endpoints `def`, `.gitignore`,
  `.env.example`, SQL Server local en Docker Compose.
- **Hito 2:** paquete `app/` por capas, `create_app()`, Alembic (migración `0001`),
  `/api/v1`, paginación, problem+json, request id, health checks, CORS configurable.
- **Hito 3:** 74 tests (unitarios con fakes + integración HTTP con BD migrada), cobertura ≥ 90 %
  obligatoria, Ruff, mypy strict, pre-commit, GitHub Actions con un job contra SQL Server 2022.

## Hito 4 — Rendimiento, escritura y Redis (propuesto)

**Objetivo:** dar a la API un uso real de escritura y medir/optimizar la lectura.

1. **CRUD** (`POST/PUT/PATCH/DELETE`) con esquemas `*Create`/`*Update` y transacciones en el service.
2. **Benchmark base** con k6 o Locust *antes* de cachear (sin medición no hay mejora demostrable).
3. **Caché Redis cache-aside** en la capa de service:
   - Claves: `api:v1:product:{id}` (TTL 300 s + jitter) y
     `api:v1:products:list:v{N}:{hash(params)}` (TTL 60 s).
   - Invalidación al escribir: `DEL` de la clave del ítem e `INCR products:version`
     (invalida todos los listados sin `SCAN`).
   - **Fail-open:** timeouts cortos; si Redis falla se registra y se va a la BD (nunca un 500).
   - Anti-stampede: lock `SET NX PX` por clave.
   - El TTL es la única defensa ante cambios hechos fuera de la API: siempre debe existir.
4. `GZipMiddleware` solo si los listados resultan grandes.

**Archivos:** `app/services/*`, `app/cache/` (nuevo), `docker-compose.yml` (+ redis), `tests/`
(fakeredis + contenedor). **Complejidad:** media-alta. **Depende de:** 3.

Nota honesta: con el volumen de ejemplo SQL Server ya sirve todo desde memoria; el valor de
Redis aquí es el patrón, la medición y su reutilización en el Hito 5.

## Hito 5 — Seguridad avanzada (propuesto)

- Refresh tokens con rotación y revocación (lista de revocación en Redis, `jti`).
- RBAC: escritura solo para `is_superuser` (dependencia `require_superuser`).
- Rate limiting en `/auth/token` (fuerza bruta) y global.
- Cabeceras de seguridad, política de contraseñas y auditoría de accesos.

**Complejidad:** media-alta. **Depende de:** 4 (Redis, endpoints de escritura).

## Hito 6 — Docker, observabilidad y despliegue (propuesto)

- Dockerfile multi-stage (con ODBC Driver 18, usuario no root) y la app en Compose.
- Logs JSON estructurados; métricas Prometheus (`/metrics`) y dashboard Grafana.
- Seguimiento de errores (Sentry opcional).
- Despliegue: Azure Container Apps + Azure SQL (encaje natural con SQL Server).
- Usuario de BD dedicado con permisos mínimos (no `sa`).

**Complejidad:** media. **Depende de:** 3.
