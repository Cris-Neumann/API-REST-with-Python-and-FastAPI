---
name: database-engineering
description: Modelos y consultas SQLAlchemy 2.x, creación de tablas con scripts/setup_db.py y particularidades de SQL Server (pyodbc, ODBC Driver 18, NVARCHAR, OFFSET/FETCH) en este proyecto. Usar al cambiar tablas, escribir consultas o resolver problemas de conexión.
---

# Base de datos

## Cambiar o añadir una tabla

1. Editar `app/models.py` (`Mapped[...]` + `mapped_column(...)`).
2. **No hay migraciones** (ADR-012). `Base.metadata.create_all` solo crea tablas que faltan:
   - Tabla nueva: basta con `python -m scripts.setup_db`.
   - Cambio en una tabla existente: en local, borrar la tabla o la BD y volver a ejecutar el script.
   - Si el usuario necesita conservar datos, proponer Alembic (está en el roadmap), no hacerlo
     por iniciativa propia.
3. Si la tabla necesita datos de ejemplo, añadirlos en `scripts/setup_db.py` (solo si está vacía).
4. Ajustar `tests/conftest.py` si los tests necesitan esos datos.

## Convenciones de modelos

- Texto de personas o lugares → `Unicode(n)` (= `NVARCHAR`, para acentos). Emails e
  identificadores → `String(n)`. Siempre con longitud.
- Columnas que se usan para filtrar → `index=True`. Claves de negocio → `unique=True`.
- Nulabilidad desde la anotación: `Mapped[str]` es NOT NULL, `Mapped[str | None]` admite NULL.
  Debe coincidir con `app/schemas.py` (si no, una fila con NULL rompe la respuesta).

## Consultas (estilo SQLAlchemy 2.0)

- Por id: `db.get(Model, id)`. Una fila: `db.scalar(select(...).where(...))`.
  Varias: `db.scalars(...).all()`. Nunca `db.query(...)`.
- Listados: `paginate(db, query, Model.id, limit, offset)` en `app/database.py`
  (hace `COUNT(*)` y la página con `ORDER BY`; SQL Server exige `ORDER BY` para `OFFSET`).
- Ver el SQL generado: `print(query.compile(dialect=mssql.dialect()))`.
- Las comparaciones de texto dependen de la collation: en SQL Server normalmente no distinguen
  mayúsculas; en SQLite (tests) sí.

## Conexión

- Todo en `DATABASE_URL` (ejemplos en `.env.example`). Caracteres especiales de la contraseña
  codificados (`@` → `%40`).
- Sin usuario en la URL (`mssql+pyodbc://@host/db?...`) → autenticación de Windows.
- `TrustServerCertificate=yes` solo en local (certificado autofirmado de Docker).

## Errores frecuentes

| Error | Causa |
|---|---|
| `IM002` / data source name not found | El driver de la URL no está instalado (ODBC Driver 18) |
| `SSL Provider ... certificate chain` | Falta `TrustServerCertificate=yes` en local |
| `Login failed for user` | Credenciales malas o autenticación SQL desactivada |
| `Cannot open database "api_db"` | La BD no existe: `python -m scripts.setup_db` la crea |
