# Tecnologías

Versiones exactas en `requirements.txt` y `requirements-dev.txt`.

## La API

| Paquete | Versión | Para qué sirve, en una frase |
|---|---|---|
| fastapi | 0.168 | Define las URLs, valida lo que llega y genera la documentación `/docs` |
| uvicorn | 0.58 | El servidor que recibe las peticiones HTTP y se las pasa a FastAPI |
| sqlalchemy | 2.1 | Escribe el SQL por nosotros a partir de clases de Python |
| pyodbc | 5.5 | El "cable" entre Python y SQL Server (necesita ODBC Driver 18 instalado) |
| pydantic-settings | 2.16 | Lee `.env` y avisa al arrancar si falta algo obligatorio |
| pyjwt | 2.15 | Crea y comprueba los tokens del login |
| pwdlib[argon2] | 0.4 | Convierte contraseñas en hashes que no se pueden revertir |
| python-multipart | 0.0.37 | Permite leer el formulario del login |
| redis | 8.2 | Cliente para hablar con Redis (la caché) |

Pydantic (los esquemas del JSON) viene incluido con FastAPI.

## Desarrollo

| Paquete | Para qué sirve |
|---|---|
| pytest | Ejecuta los tests |
| httpx2 | Lo usa el cliente de pruebas de FastAPI para simular peticiones |
| fakeredis | Un Redis falso en memoria, para testear la caché sin instalar Redis |
| ruff | Revisa errores comunes y formatea el código |

## Servicios externos

| Servicio | Obligatorio | Notas |
|---|---|---|
| SQL Server | Sí (o SQLite para probar) | `docker compose up -d` levanta uno local |
| Redis | No | Sin Redis la API funciona igual, sin caché. En Windows requiere Docker |
| ODBC Driver 18 | Solo con SQL Server | Descarga de Microsoft |

## Retirado

| Antes | Motivo |
|---|---|
| python-jose, passlib | Sin mantenimiento; reemplazados por PyJWT y pwdlib |
| python-dotenv | pydantic-settings ya lee `.env` |
| `sql_scripts/*.sql` | Reemplazados por `scripts/setup_db.py` |
| Alembic, mypy, uv, pre-commit | Retirados en la simplificación (ADR-012) |
