# Auditoría técnica

Problemas encontrados en el código original (commit `04de830`, febrero 2024) y cómo quedan
en la versión simplificada actual. La evidencia se obtuvo ejecutando el código original.

## Lo que se comprobó en el original

| Prueba | Resultado |
|---|---|
| `pip install -r requirements.txt` y arrancar | Fallaba: faltaba `pyodbc` (y passlib, jose, bcrypt) |
| `GET /clientes/id_cliente=999` | `200 []` en vez de 404 |
| `GET /clientes` con un nombre NULL en la BD | `500` |
| Login de un usuario desactivado | Recibía token |
| `GET /clientes/...` con un token falso | `200`: el token nunca se revisaba |

## Problemas y estado actual

| Prioridad | Problema original | Cómo quedó | Test que lo cubre |
|---|---|---|---|
| Crítica | Rutas de datos sin protección (token emitido pero nunca validado) | `get_current_user` en todos los routers de datos | `test_routes_require_token`, `test_invalid_token_is_rejected` |
| Crítica | Contraseñas en texto plano | Hash Argon2 | `test_password_is_stored_as_hash` |
| Crítica | Clave JWT escrita en el código (repo público) | `JWT_SECRET_KEY` obligatoria en `.env`. **La clave antigua está en el historial de git: no reutilizarla** | — |
| Crítica | `requirements.txt` incompleto y sin versiones | Versiones fijadas, `requirements-dev.txt` aparte | CI |
| Alta | `async def` con base de datos síncrona (bloqueaba el servidor) | Rutas `def` | — |
| Alta | Usuarios inactivos podían entrar | Rechazados en login y en cada petición | `test_login_failures_return_401_with_same_message`, `test_token_stops_working_when_user_is_deactivated` |
| Alta | Nulos en la BD rompían las respuestas (500) | Columnas `NOT NULL` alineadas con los esquemas | — |
| Alta | Búsqueda por id devolvía lista y nunca 404 | Objeto o 404 | `test_unknown_customer_returns_404` |
| Alta | Tablas creadas al importar la app; scripts SQL duplicados | Un solo script explícito (`scripts/setup_db.py`) | — |
| Alta | Servidor y BD escritos en el código | `DATABASE_URL` en `.env` | — |
| Media | Rutas no REST (`/clientes/pais={pais}`) | `/api/v1/customers?country=` | `test_filter_customers_by_country_with_accents` |
| Media | Función duplicada, consultas con código inútil, sin índices | Código limpio, `select()`, índices en filtros | `test_pagination` |
| Media | Esquema de usuario exponía la contraseña | `UserOut` sin contraseña | `test_me_returns_user_without_password` |
| Media | Sin paginación | `limit` (máx. 100) y `offset` | `test_invalid_query_params_return_422` |
| Media | Sin logging ni health check | `logging` básico y `/health` (503 si la BD no responde) | `test_health_reports_503_when_database_is_down` |
| Baja | Nombres inconsistentes, erratas (`costumer`, dato `cierra`) | Nombres en inglés, dato corregido a `sierra` | `ruff` |
| — | Sin tests, sin `.gitignore`, sin CI | 29 tests, `.gitignore`, GitHub Actions | CI |

## Cambios incompatibles con el original

- Rutas en inglés bajo `/api/v1`; los listados devuelven `{items, total, limit, offset}`.
- Tablas `customers`, `products` y `users` con columnas en inglés: una BD creada con los
  antiguos `sql_scripts/` hay que recrearla con `python -m scripts.setup_db`.

## Simplificaciones conscientes (ADR-012)

Se probó una versión con capas, Alembic, mypy estricto y errores RFC 9457, y se retiró para que
el proyecto se pueda entender por completo. Contrapartidas aceptadas:

- **Sin migraciones:** cambiar un modelo en una BD existente obliga a recrearla.
- **Errores en el formato estándar de FastAPI** (`{"detail": ...}`), sin `request_id`.
- **La CI solo prueba con SQLite**, no contra SQL Server real.
