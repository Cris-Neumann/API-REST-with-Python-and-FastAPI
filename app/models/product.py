from sqlalchemy import CheckConstraint, Unicode
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("stock_quantity >= 0", name="stock_quantity_non_negative"),
        CheckConstraint("sale_price >= 0", name="sale_price_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Unicode(100))
    stock_quantity: Mapped[int]
    origin_country: Mapped[str] = mapped_column(Unicode(100), index=True)
    destination_city: Mapped[str] = mapped_column(Unicode(100))
    sale_price: Mapped[int]
