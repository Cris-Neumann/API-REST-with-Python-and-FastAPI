"""Rutas de clientes. Todas exigen un token válido."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from sqlalchemy import select

from app import cache
from app.database import DbSession, paginate
from app.models import Customer
from app.schemas import CustomerOut, Page
from app.security import get_current_user

# dependencies=[...] aplica el login a todas las rutas de este archivo.
router = APIRouter(
    prefix="/customers", tags=["customers"], dependencies=[Depends(get_current_user)]
)


@router.get("")
def list_customers(
    db: DbSession,
    response: Response,
    country: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[CustomerOut]:
    """Lista paginada de clientes. Filtro opcional por país."""
    # 1. ¿Ya está en Redis? Entonces se responde sin tocar la base de datos.
    key = f"customers:list:{country}:{limit}:{offset}"
    cached = cache.read(key)
    if cached is not None:
        response.headers["X-Cache"] = "HIT"
        return Page[CustomerOut](**cached)

    # 2. Si no, se consulta la base de datos...
    query = select(Customer)
    if country:
        query = query.where(Customer.country == country)
    rows, total = paginate(db, query, Customer.id, limit, offset)
    page = Page[CustomerOut](
        items=[CustomerOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )

    # 3. ...y se guarda en Redis para las siguientes peticiones.
    cache.save(key, page.model_dump())
    response.headers["X-Cache"] = "MISS"
    return page


@router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(customer_id: Annotated[int, Path(gt=0)], db: DbSession) -> Customer:
    """Un cliente por id, o 404 si no existe."""
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise HTTPException(status_code=404, detail="Customer not found")
    return customer
