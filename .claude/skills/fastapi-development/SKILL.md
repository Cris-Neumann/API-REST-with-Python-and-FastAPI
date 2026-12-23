---
name: fastapi-development
description: Añadir o cambiar rutas, routers, esquemas o la caché Redis de esta API FastAPI. Usar al crear un recurso o endpoint nuevo, cambiar el JSON de respuesta, añadir filtros o paginación, o cachear un listado.
---

# Desarrollo con FastAPI en este proyecto

Reglas generales en `CLAUDE.md`. Aquí, el paso a paso. Estructura plana: no crear capas
services/repositories.

## Añadir un recurso de solo lectura (ejemplo: `orders`)

1. **Tabla** en `app/models.py` (copiar el estilo de `Product`). Ver skill `database-engineering`.
2. **Esquema** en `app/schemas.py`: `OrderOut(BaseModel)` con
   `model_config = ConfigDict(from_attributes=True)`.
3. **Router** `app/routers/orders.py`, copiando `products.py`:
   - `router = APIRouter(prefix="/orders", tags=["orders"], dependencies=[Depends(get_current_user)])`
   - Listado: parámetros con `Annotated[..., Query(...)]` acotados (`max_length`, `ge`, `le`),
     `paginate(db, query, Order.id, limit, offset)` y respuesta `Page[OrderOut]`.
   - Por id: `Annotated[int, Path(gt=0)]`, `db.get(Order, id)`, 404 con `HTTPException`.
4. **Registrar** en `app/main.py`: `app.include_router(orders.router, prefix="/api/v1")`.
5. **Tests** en `tests/test_api.py` (y añadir las URLs a `test_routes_require_token`).
6. Actualizar la tabla de endpoints del README.

## Cachear un listado con Redis

Patrón usado en `customers.py` y `products.py`:

```python
key = f"orders:list:{status}:{limit}:{offset}"  # un valor por cada parámetro
cached = cache.read(key)
if cached is not None:
    response.headers["X-Cache"] = "HIT"
    return Page[OrderOut](**cached)
# ... consulta ...
cache.save(key, page.model_dump())
response.headers["X-Cache"] = "MISS"
```

- La clave debe incluir **todos** los parámetros que cambian la respuesta.
- No cachear `/auth/*` ni nada que dependa del usuario logueado.
- Si se añaden escrituras: tras escribir, borrar las claves `"<recurso>:list:*"` (o bajar el TTL).
- `cache.read`/`cache.save` ya toleran que Redis falle: no añadir `try` alrededor.

## Reglas rápidas

- Rutas `def`, nunca `async def` (la BD es síncrona).
- Códigos: 200 lectura, 201 creación, 204 borrado, 401 sin login, 404 no existe, 422 parámetros mal.
- Mantener el código explícito y con comentarios en español: el autor está aprendiendo.

## Antes de terminar

- [ ] Router protegido con `get_current_user`.
- [ ] Parámetros acotados y listado paginado.
- [ ] `ruff check . && ruff format --check . && pytest` en verde.
- [ ] README y `docs/architecture.md` al día si cambiaron las rutas.
