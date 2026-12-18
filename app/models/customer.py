from sqlalchemy import CheckConstraint, String, Unicode
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Customer(Base):
    __tablename__ = "customers"
    __table_args__ = (
        CheckConstraint("age >= 0 AND age <= 150", name="age_range"),
        CheckConstraint("monthly_income >= 0", name="monthly_income_non_negative"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    national_id: Mapped[str] = mapped_column(String(20), unique=True)
    first_name: Mapped[str] = mapped_column(Unicode(50))
    last_name: Mapped[str] = mapped_column(Unicode(50))
    age: Mapped[int]
    country: Mapped[str] = mapped_column(Unicode(100), index=True)
    monthly_income: Mapped[int]
