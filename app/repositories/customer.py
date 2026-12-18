from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Customer
from app.repositories.base import paginate


class CustomerRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get(self, customer_id: int) -> Customer | None:
        return self._session.get(Customer, customer_id)

    def list(
        self, *, country: str | None, limit: int, offset: int
    ) -> tuple[Sequence[Customer], int]:
        stmt = select(Customer)
        if country is not None:
            stmt = stmt.where(Customer.country == country)
        return paginate(self._session, stmt, order_by=Customer.id, limit=limit, offset=offset)
