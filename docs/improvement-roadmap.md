# Roadmap

## Hecho

- Seguridad corregida: login JWT obligatorio, hash Argon2, secretos en `.env`, inactivos bloqueados.
- Rutas REST bajo `/api/v1` con paginación, filtros y 404 reales.
- Caché Redis opcional para los listados, con caducidad de 60 s y sin romper la API si Redis cae.
- 29 tests, Ruff y GitHub Actions.
- Estructura simplificada para poder entenderla (ADR-012).

## Siguientes pasos (en orden recomendado)

Cada paso es pequeño y se puede aprender por separado.

| # | Paso | Qué se aprende | Esfuerzo |
|---|---|---|---|
| 1 | **Endpoints de escritura** (`POST`, `PUT`, `DELETE`) solo para `is_superuser` | Validación de entrada, códigos 201/204/409, autorización por roles | Medio |
| 2 | **Invalidar la caché al escribir** (borrar las claves del recurso) | El problema clásico de los datos desactualizados | Bajo (requiere 1) |
| 3 | **Migraciones con Alembic** | Cambiar tablas sin perder datos | Medio |
| 4 | **Rate limiting en el login** (con Redis) | Proteger contra fuerza bruta | Bajo |
| 5 | **Dockerfile de la API** | Empaquetar y desplegar | Medio |
| 6 | **Tests contra SQL Server real en la CI** | Diferencias entre bases de datos | Medio |
| 7 | **Despliegue en la nube** (por ejemplo Azure + Azure SQL) | Configuración por entornos | Medio |

Nada de esta tabla está implementado todavía.
