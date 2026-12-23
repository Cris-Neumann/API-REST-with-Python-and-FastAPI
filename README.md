<h1 align="center">Customers & Products API</h1>

<p align="center">
API REST con <b>FastAPI</b> y <b>SQL Server</b>: login con <b>JWT</b>, contraseñas con hash,
paginación, caché con <b>Redis</b> y tests automáticos.
</p>

## Qué hace

Ofrece por HTTP los datos de **clientes** y **productos** guardados en SQL Server:

- Para ver datos hay que **iniciar sesión** y enviar el token en cada petición.
- Los listados vienen **paginados** y se pueden **filtrar por país**.
- Las respuestas de los listados se guardan unos segundos en **Redis** para responder más rápido.
  Si Redis no está disponible, la API funciona igual.

## Cómo está organizado

```
app/
  main.py           Arranca la API y junta todas las rutas. Tiene /health.
  config.py         Lee la configuración del archivo .env.
  database.py       Conexión a la base de datos y función de paginación.
  models.py         Las tablas: Customer, Product, User.
  schemas.py        La forma del JSON que devuelve la API.
  security.py       Contraseñas con hash, creación y validación de tokens JWT.
  cache.py          Lectura y escritura en Redis.
  routers/
    auth.py         POST /auth/token (login) y GET /auth/me
    customers.py    GET /customers y GET /customers/{id}
    products.py     GET /products y GET /products/{id}
scripts/setup_db.py Crea la base de datos, las tablas y los datos de ejemplo.
tests/              Tests automáticos (no necesitan SQL Server ni Redis).
```

### Qué pasa en una petición

Ejemplo: `GET /api/v1/customers?country=Chile`

```mermaid
flowchart LR
    C[Cliente] --> R[routers/customers.py]
    R --> S{security.py<br/>¿token válido?}
    S -- no --> E[401]
    S -- sí --> K{cache.py<br/>¿está en Redis?}
    K -- sí --> H[Responde desde Redis<br/>X-Cache: HIT]
    K -- no --> D[(SQL Server)]
    D --> G[Guarda en Redis 60 s<br/>X-Cache: MISS]
```

1. **`routers/customers.py`** recibe la petición y valida los parámetros (por ejemplo, `limit` entre 1 y 100).
2. **`security.py`** revisa el token. Si falta, no es válido, caducó o el usuario fue desactivado, responde **401**.
3. **`cache.py`** busca la respuesta en Redis. Si está, responde ya.
4. Si no está, se consulta la base de datos (**`database.py`** + **`models.py`**), se arma el JSON
   (**`schemas.py`**) y se guarda en Redis durante 60 segundos.

### Cómo funciona el login

1. `POST /api/v1/auth/token` con email y contraseña devuelve un **token** que dura 15 minutos.
2. Las siguientes peticiones llevan la cabecera `Authorization: Bearer <token>`.
3. Las contraseñas nunca se guardan tal cual: se guarda un **hash** (Argon2) que no se puede revertir.

## Puesta en marcha

**Requisitos:** Python 3.12 o superior y una base de datos. Para SQL Server hace falta el
[ODBC Driver 18](https://learn.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server).
Para probar rápido puedes usar SQLite, que no requiere instalar nada.

```bash
# 1. Entorno virtual e instalación
python -m venv .venv
.venv\Scripts\activate          # en Linux/Mac: source .venv/bin/activate
pip install -r requirements-dev.txt

# 2. Configuración: copia el ejemplo y edítalo (elige la línea DATABASE_URL que quieras)
copy .env.example .env          # en Linux/Mac: cp .env.example .env

# 3. (Opcional) SQL Server y Redis con Docker
docker compose up -d

# 4. Base de datos: crea tablas y datos de ejemplo
python -m scripts.setup_db

# 5. Arrancar la API
uvicorn app.main:app --reload
```

Abre <http://127.0.0.1:8000/docs>, pulsa **Authorize** y entra con `admin@example.com` y la
contraseña que pusiste en `SEED_USER_PASSWORD`.

## Endpoints

| Método | Ruta | Login | Qué devuelve |
|---|---|---|---|
| POST | `/api/v1/auth/token` | — | Un token (`username` = email) |
| GET | `/api/v1/auth/me` | ✅ | Tu usuario |
| GET | `/api/v1/customers?country=&limit=&offset=` | ✅ | Clientes paginados |
| GET | `/api/v1/customers/{id}` | ✅ | Un cliente (404 si no existe) |
| GET | `/api/v1/products?origin_country=&limit=&offset=` | ✅ | Productos paginados |
| GET | `/api/v1/products/{id}` | ✅ | Un producto (404 si no existe) |
| GET | `/health` | — | Si la API y la base de datos responden |

Ejemplo de respuesta paginada:

```json
{"items": [{"id": 1, "national_id": "43986759", "first_name": "Juan", "last_name": "Perez",
            "age": 45, "country": "Chile", "monthly_income": 2300000}],
 "total": 4, "limit": 1, "offset": 0}
```

## Tests

```bash
pytest -v                       # 29 tests, usan SQLite temporal y un Redis falso
ruff check . && ruff format .   # revisa y formatea el código
```

GitHub Actions ejecuta lo mismo en cada Pull Request.

## Más documentación

[Arquitectura](docs/architecture.md) · [Auditoría](docs/technical-audit.md) ·
[Roadmap](docs/improvement-roadmap.md) · [Tecnologías](docs/technology-stack.md) ·
[Decisiones](docs/architecture-decisions.md)
