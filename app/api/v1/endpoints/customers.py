from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import CustomerServiceDep, get_current_user
from app.api.errors import COMMON_ERROR_RESPONSES, PROBLEM_JSON
from app.models import Customer
from app.schemas.common import Page
from app.schemas.customer import CustomerQuery, CustomerRead

router = APIRouter(
    prefix="/customers",
    tags=["customers"],
    dependencies=[Depends(get_current_user)],
    responses=COMMON_ERROR_RESPONSES,
)


@router.get("", summary="List customers (paginated, optional country filter)")
def list_customers(
    query: Annotated[CustomerQuery, Query()], service: CustomerServiceDep
) -> Page[CustomerRead]:
    return service.list(query)


@router.get(
    "/{customer_id}",
    response_model=CustomerRead,
    summary="Get a customer by id",
    responses={404: {"description": "Customer not found", "content": {PROBLEM_JSON: {}}}},
)
def get_customer(customer_id: Annotated[int, Path(gt=0)], service: CustomerServiceDep) -> Customer:
    return service.get(customer_id)
