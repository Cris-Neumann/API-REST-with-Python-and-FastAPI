from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Product
from app.repositories.base import paginate


class ProductRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, product_id: int) -> Product | None:
        return self._session.get(Product, product_id)

    def list(
        self, *, origin_country: str | None, limit: int, offset: int
    ) -> tuple[Sequence[Product], int]:
        stmt = select(Product)
        if origin_country is not None:
            stmt = stmt.where(Product.origin_country == origin_country)
        return paginate(self._session, stmt, order_by=Product.id, limit=limit, offset=offset)
