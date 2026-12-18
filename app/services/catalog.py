"""Read use cases for customers and products."""

from app.core.exceptions import NotFoundError
from app.models import Customer, Product
from app.repositories.customer import CustomerRepository
from app.repositories.product import ProductRepository
from app.schemas.common import Page
from app.schemas.customer import CustomerQuery, CustomerRead
from app.schemas.product import ProductQuery, ProductRead


class CustomerService:
    def __init__(self, repository: CustomerRepository) -> None:
        self._repository = repository

    def get(self, customer_id: int) -> Customer:
        customer = self._repository.get(customer_id)
        if customer is None:
            raise NotFoundError("Customer", customer_id)
        return customer

    def list(self, query: CustomerQuery) -> Page[CustomerRead]:
        items, total = self._repository.list(
            country=query.country, limit=query.limit, offset=query.offset
        )
        return Page[CustomerRead](
            items=[CustomerRead.model_validate(item) for item in items],
            total=total,
            limit=query.limit,
            offset=query.offset,
        )


class ProductService:
    def __init__(self, repository: ProductRepository) -> None:
        self._repository = repository

    def get(self, product_id: int) -> Product:
        product = self._repository.get(product_id)
        if product is None:
            raise NotFoundError("Product", product_id)
        return product

    def list(self, query: ProductQuery) -> Page[ProductRead]:
        items, total = self._repository.list(
            origin_country=query.origin_country, limit=query.limit, offset=query.offset
        )
        return Page[ProductRead](
            items=[ProductRead.model_validate(item) for item in items],
            total=total,
            limit=query.limit,
            offset=query.offset,
        )
