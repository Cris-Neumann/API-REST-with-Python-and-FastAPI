# Arquitectura

Estado **actual** del código (tras los hitos 1–3). Lo pendiente está en
[improvement-roadmap.md](improvement-roadmap.md).

## Visión general

Arquitectura por capas con dependencias en un solo sentido:

```mermaid
flowchart TB
    subgraph HTTP["app/api"]
        MW[middleware.py<br/>request id + log de acceso + red de seguridad 500]
        EH[errors.py<br/>problem+json]
        EP[v1/endpoints<br/>auth · customers · products]
        HL[health.py]
        DP[deps.py<br/>cableado de dependencias]
    end
    subgraph Dominio
        SV[services<br/>AuthService · CustomerService · ProductService]
        EX[core/exceptions.py]
    end
    subgraph Datos
        RP[repositories<br/>select + paginate]
        MD[models]
        DB1[db/session.py<br/>engine + pool]
    end
    CORE[core/config.py · core/security.py · core/logging.py]
    EP --> DP --> SV --> RP --> MD
    RP --> DB1 --> SQL[(SQL Server)]
    SV --> EX
    EH -. traduce .-> EX
    DP --> CORE
    SV --> CORE
    ALB[migrations/ Alembic] --> SQL
```

| Capa | Sabe de HTTP | Sabe de SQLAlchemy | Responsabilidad |
|---|---|---|---|
| `api/` | Sí | Solo `Session` vía deps | Validar entrada, autenticar, delegar, serializar |
| `services/` | No | No | Reglas de negocio; lanza errores de dominio |
| `repositories/` | No | Sí | Consultas; devuelve modelos ORM |
| `models/` + `db/` | No | Sí | Mapeo tabla ↔ clase, engine, pool, sesión |
| `core/` | No | No (salvo `URL`) | Configuración, seguridad, logging, errores |

Por qué separar así: los routers quedan triviales, los services se prueban con repositorios
falsos (`tests/unit/test_services.py`) y la capa de repositorio es el punto natural donde
añadir caché más adelante (Hito 4) sin tocar endpoints.

## Ciclo de vida de una petición

```mermaid
sequenceDiagram
    autonumber
    participant C as Cliente
    participant M as request_context_middleware
    participant F as FastAPI (routing + validación)
    participant A as get_current_user
    participant S as CustomerService
    participant R as CustomerRepository
    participant DB as SQL Server
    C->>M: GET /api/v1/customers?country=Chile&limit=10
    M->>M: request_id (X-Request-ID válido o uuid4) → ContextVar
    M->>F: call_next
    F->>F: CustomerQuery (limit 1..100, offset ≥ 0, country ≤ 100, sin extras) → 422 si falla
    F->>A: Bearer token (OAuth2PasswordBearer)
    A->>A: PyJWT: firma, exp, iss, aud, type=access
    A->>R: users.get(sub) — ¿existe y está activo?
    A-->>F: User (o 401 + WWW-Authenticate)
    F->>S: list(query) [threadpool, endpoint def]
    S->>R: list(country, limit, offset)
    R->>DB: SELECT count(*) ... ; SELECT ... ORDER BY id OFFSET/FETCH
    DB-->>R: filas
    R-->>S: (items, total)
    S-->>F: Page[CustomerRead]
    F-->>M: 200 JSON
    M-->>C: + X-Request-ID, log "GET /api/v1/customers -> 200 (x ms)"
```

Errores: `NotFoundError`/`AuthenticationError` → 404/401, `RequestValidationError` → 422,
`OperationalError` (BD caída) → 503, cualquier otra excepción → 500 genérico. Todos con
`application/problem+json`, `request_id` y sin trazas internas.

## Autenticación y autorización

```mermaid
sequenceDiagram
    participant C as Cliente
    participant T as POST /api/v1/auth/token
    participant AS as AuthService
    participant U as UserRepository
    C->>T: username=email, password (form)
    T->>AS: login(email, password)
    AS->>U: get_by_email
    alt email desconocido
        AS->>AS: burn_password_check (iguala el tiempo)
        AS-->>C: 401 "Incorrect email or password"
    else clave incorrecta o usuario inactivo
        AS-->>C: 401 (mismo mensaje)
    else OK
        AS-->>C: 200 {access_token, token_type: bearer, expires_in}
    end
    Note over C,AS: JWT HS256 {sub=user.id, type, iss, aud, iat, nbf, exp} — 15 min por defecto
```

- **Autenticación:** todo router de datos declara `dependencies=[Depends(get_current_user)]`.
  En cada petición se revalida que el usuario siga existiendo y activo, así que desactivar un
  usuario invalida sus tokens de inmediato (a costa de una consulta por PK por petición).
- **Autorización:** hoy cualquier usuario activo puede leer. `is_superuser` está en el modelo y
  en `/auth/me`, pero aún no hay endpoints que lo requieran (RBAC está planificado en el Hito 5).

## API ↔ SQLAlchemy ↔ SQL Server

```mermaid
flowchart LR
    EP[endpoint def] -->|Depends get_db| SF[sessionmaker<br/>autoflush=False<br/>expire_on_commit=False]
    SF --> ENG[Engine lru_cache<br/>QueuePool 5+10<br/>pool_pre_ping · pool_recycle 1800s]
    ENG -->|mssql+pyodbc URL.create| ODBC[ODBC Driver 18]
    ODBC --> SQL[(SQL Server)]
    ALB[alembic upgrade head] --> SQL
```

- La URL se construye con `URL.create` (escapa contraseñas con caracteres especiales). Sin
  `DB_USER`, SQLAlchemy usa autenticación integrada de Windows (`Trusted_Connection`).
- `pool_pre_ping` descarta conexiones muertas; `pool_recycle` evita cortes por inactividad.
- El engine se crea perezosamente y se libera en el `lifespan` al apagar la app.
- Tipos: texto de personas/lugares en `NVARCHAR` (`Unicode`) para acentos; `IDENTITY` para PK;
  `BIT` para booleanos; índices en `country` y `origin_country`; `CHECK` de rangos.

## Arranque

1. `uvicorn app.main:app` importa `app.main`, que ejecuta `create_app()`.
2. `get_settings()` valida la configuración: sin `JWT_SECRET_KEY` (≥ 32 caracteres) la app no arranca.
3. Se configuran logging, CORS (solo si hay `CORS_ORIGINS`), middleware, handlers y routers.
4. **No** se toca la base de datos al arrancar: el esquema lo gestiona Alembic y la primera
   conexión ocurre con la primera petición (`/health/ready` sirve para comprobarlo).
