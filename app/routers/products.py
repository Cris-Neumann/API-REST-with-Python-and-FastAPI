"""Rutas de productos. Todas exigen un token válido. Funcionan igual que las de clientes."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from sqlalchemy import select

from app import cache
from app.database import DbSession, paginate
from app.models import Product
from app.schemas import Page, ProductOut
from app.security import get_current_user

router = APIRouter(prefix="/products", tags=["products"], dependencies=[Depends(get_current_user)])


@router.get("")
def list_products(
    db: DbSession,
    response: Response,
    origin_country: Annotated[str | None, Query(max_length=100)] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> Page[ProductOut]:
    """Lista paginada de productos. Filtro opcional por país de origen."""
    key = f"products:list:{origin_country}:{limit}:{offset}"
    cached = cache.read(key)
    if cached is not None:
        response.headers["X-Cache"] = "HIT"
        return Page[ProductOut](**cached)

    query = select(Product)
    if origin_country:
        query = query.where(Product.origin_country == origin_country)
    rows, total = paginate(db, query, Product.id, limit, offset)
    page = Page[ProductOut](
        items=[ProductOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )

    cache.save(key, page.model_dump())
    response.headers["X-Cache"] = "MISS"
    return page


@router.get("/{product_id}", response_model=ProductOut)
def get_product(product_id: Annotated[int, Path(gt=0)], db: DbSession) -> Product:
    """Un producto por id, o 404 si no existe."""
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
