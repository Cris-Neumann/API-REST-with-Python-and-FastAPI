# Arquitectura

Versión simplificada (2.0). Pocos archivos y planos a propósito, para que el recorrido de una
petición se pueda seguir leyendo el código de arriba abajo.

## Piezas

```mermaid
flowchart TB
    MAIN[main.py<br/>crea la app y junta las rutas]
    MAIN --> RA[routers/auth.py]
    MAIN --> RC[routers/customers.py]
    MAIN --> RP[routers/products.py]
    RA --> SEC[security.py<br/>hash + JWT]
    RC --> SEC
    RP --> SEC
    RC --> CACHE[cache.py]
    RP --> CACHE
    CACHE --> REDIS[(Redis<br/>opcional)]
    RA --> DB[database.py + models.py]
    RC --> DB
    RP --> DB
    DB --> SQL[(SQL Server)]
    RC --> SCH[schemas.py<br/>forma del JSON]
    RP --> SCH
    CFG[config.py<br/>.env] -.-> SEC
    CFG -.-> DB
    CFG -.-> CACHE
```

| Archivo | Qué hace |
|---|---|
| `main.py` | Crea la app, monta las rutas bajo `/api/v1` y define `/health` |
| `config.py` | Lee `.env` y valida la configuración al arrancar (sin `JWT_SECRET_KEY` no arranca) |
| `database.py` | Conexión (`engine`), sesión por petición (`get_db`) y `paginate()` |
| `models.py` | Las tres tablas |
| `schemas.py` | El JSON de salida; `UserOut` nunca incluye la contraseña |
| `security.py` | Hash Argon2, crear token, `get_current_user` (protege rutas) |
| `cache.py` | Guarda y lee respuestas en Redis con caducidad |
| `routers/` | Las URLs. Cada función hace su consulta directamente |

## Recorrido de una petición

```mermaid
sequenceDiagram
    participant C as Cliente
    participant R as routers/customers.py
    participant S as security.py
    participant K as cache.py / Redis
    participant D as SQL Server
    C->>R: GET /api/v1/customers?country=Chile (Bearer token)
    R->>R: valida country, limit (1-100), offset (≥0) → 422 si no
    R->>S: get_current_user(token)
    S->>D: SELECT usuario por id (¿existe y está activo?)
    S-->>R: usuario (o 401)
    R->>K: read("customers:list:Chile:50:0")
    alt está en Redis
        K-->>R: JSON guardado
        R-->>C: 200, X-Cache: HIT
    else no está, caducó o Redis caído
        R->>D: SELECT COUNT(*) ... ; SELECT ... ORDER BY id OFFSET/FETCH
        D-->>R: filas
        R->>K: save(clave, JSON, 60 s)
        R-->>C: 200, X-Cache: MISS
    end
```

## Login (JWT)

```mermaid
sequenceDiagram
    participant C as Cliente
    participant A as routers/auth.py
    participant D as SQL Server
    C->>A: POST /api/v1/auth/token (email + contraseña)
    A->>D: SELECT usuario por email
    alt no existe, clave mala o inactivo
        A-->>C: 401 "Incorrect email or password"
    else correcto
        A-->>C: 200 {access_token, token_type: bearer}
    end
    Note over C,A: El token lleva el id del usuario (sub) y caduca en 15 min (exp).<br/>Está firmado con JWT_SECRET_KEY: si alguien lo modifica, la firma deja de valer.
```

## Caché Redis

- **Qué se guarda:** solo los listados (`/customers`, `/products`), ya serializados a JSON.
- **Cuánto dura:** `CACHE_TTL_SECONDS` (60 s). La API es de solo lectura, así que no hace falta
  invalidar nada: la caducidad basta. Si un día hay endpoints de escritura, habrá que borrar
  las claves afectadas al escribir.
- **Si Redis falla:** timeout de 0,3 s, aviso en el log y consulta normal a la base de datos.

## Base de datos

- La URL completa está en `DATABASE_URL` (ejemplos en `.env.example`).
- `pool_pre_ping=True` descarta conexiones caídas antes de usarlas.
- Las tablas se crean con `python -m scripts.setup_db` (`Base.metadata.create_all`), nunca al
  importar la app. Sin migraciones: cambiar un modelo en una BD existente requiere recrearla.
- En SQL Server: texto con acentos como `NVARCHAR` (`Unicode`), ids `IDENTITY`, booleanos `BIT`,
  índices en `country` y `origin_country`, y `OFFSET ... FETCH` para paginar.
