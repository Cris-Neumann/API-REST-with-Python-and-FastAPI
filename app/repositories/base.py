from collections.abc import Sequence
from typing import Any

from sqlalchemy import Select, func, select
from sqlalchemy.orm import InstrumentedAttribute, Session


def paginate[ModelT](
    session: Session,
    stmt: Select[ModelT],
    *,
    order_by: InstrumentedAttribute[Any],
    limit: int,
    offset: int,
) -> tuple[Sequence[ModelT], int]:
    """Return one page of ``stmt`` plus the total row count.

    SQL Server only accepts OFFSET/FETCH with an ORDER BY, and a stable order is
    required anyway for pages not to overlap.
    """
    total = session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    items = session.scalars(stmt.order_by(order_by).limit(limit).offset(offset)).all()
    return items, total or 0
