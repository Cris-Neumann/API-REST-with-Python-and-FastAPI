---
name: fastapi-development
description: Add or change endpoints, routers, schemas, services or dependencies in this FastAPI project. Use when creating a new resource or endpoint, changing an API contract, adding query parameters or pagination, or wiring a new dependency.
---

# FastAPI development in this project

Project-wide rules (layers, conventions, security) live in `CLAUDE.md`; this skill is the
step-by-step procedure.

## Add a new read resource (example: `orders`)

Do the layers bottom-up, mirroring `customers`:

1. **Model** `app/models/order.py` with `Mapped[...]` columns; export it in `app/models/__init__.py`.
   Then follow the `database-engineering` skill to create the migration.
2. **Schemas** `app/schemas/order.py`:
   - `OrderRead(BaseModel)` with `model_config = ConfigDict(from_attributes=True)`.
   - `OrderQuery(PaginationParams)` for filters; constrain every field (`min_length`, `max_length`, `ge`...).
     `PaginationParams` has `extra="forbid"`, so unknown query params return 422.
3. **Repository** `app/repositories/order.py`: `get()` with `session.get`, `list()` building a
   `select()` and returning `paginate(...)` with `order_by=Order.id`.
4. **Service** in `app/services/` : raise `NotFoundError("Order", id)`, never `HTTPException`.
5. **Dependency** in `app/api/deps.py`: `get_order_service` + `OrderServiceDep = Annotated[...]`.
6. **Router** `app/api/v1/endpoints/orders.py`:
   ```python
   router = APIRouter(
       prefix="/orders",
       tags=["orders"],
       dependencies=[Depends(get_current_user)],
       responses=COMMON_ERROR_RESPONSES,
   )


   @router.get("", summary="List orders")
   def list_orders(query: Annotated[OrderQuery, Query()], service: OrderServiceDep) -> Page[OrderRead]:
       return service.list(query)


   @router.get(
       "/{order_id}",
       response_model=OrderRead,
       responses={404: {"description": "Order not found", "content": {PROBLEM_JSON: {}}}},
   )
   def get_order(order_id: Annotated[int, Path(gt=0)], service: OrderServiceDep) -> Order:
       return service.get(order_id)
   ```
7. Register it in `app/api/v1/router.py`.
8. Tests: unit test for the service with a fake repository, integration tests (add the resource to
   `RESOURCES` in `tests/integration/test_catalog.py` if it shares the catalogue contract, and to
   `test_protected_routes_require_a_token`). See the `api-testing` skill.

## Rules of thumb

- `def`, not `async def`, for anything touching the SQLAlchemy session (see ADR-003).
- Return ORM objects + `response_model=...Read` for single items; return `Page[...]` for lists.
- Status codes: 200 read, 201 + `Location` for create, 204 for delete, 404 missing,
  409 conflict (unique violation), 422 validation. Errors always via domain exceptions so
  `app/api/errors.py` renders problem+json.
- New domain error: subclass `AppError` in `app/core/exceptions.py` with a `status_code`.
- Keep routers thin: no SQL, no business rules.
- Document responses (`summary`, `responses=`) so `/docs` stays accurate.

## Checklist before finishing

- [ ] Router protected with `get_current_user` (unless intentionally public, like `/health`).
- [ ] Query/path params constrained; list endpoint paginated with a stable order.
- [ ] No secrets or password hashes in any response schema.
- [ ] `uv run ruff check . && uv run mypy app scripts tests && uv run pytest --cov` green.
- [ ] README endpoint table and `docs/architecture.md` updated if the API surface changed.
