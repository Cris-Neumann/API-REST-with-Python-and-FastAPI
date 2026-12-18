"""Importing this package registers every model on ``Base.metadata`` (needed by Alembic)."""

from app.models.customer import Customer
from app.models.product import Product
from app.models.user import User

__all__ = ["Customer", "Product", "User"]
