from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import ProductServiceDep, get_current_user
from app.api.errors import COMMON_ERROR_RESPONSES, PROBLEM_JSON
from app.models import Product
from app.schemas.common import Page
from app.schemas.product import ProductQuery, ProductRead

router = APIRouter(
    prefix="/products",
    tags=["products"],
    dependencies=[Depends(get_current_user)],
    responses=COMMON_ERROR_RESPONSES,
)


@router.get("", summary="List products (paginated, optional origin country filter)")
def list_products(
    query: Annotated[ProductQuery, Query()], service: ProductServiceDep
) -> Page[ProductRead]:
    return service.list(query)


@router.get(
    "/{product_id}",
    response_model=ProductRead,
    summary="Get a product by id",
    responses={404: {"description": "Product not found", "content": {PROBLEM_JSON: {}}}},
)
def get_product(product_id: Annotated[int, Path(gt=0)], service: ProductServiceDep) -> Product:
    return service.get(product_id)
