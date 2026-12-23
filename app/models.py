"""Tablas de la base de datos (modelos de SQLAlchemy).

Unicode = NVARCHAR en SQL Server, necesario para guardar acentos y eñes.
"""

from sqlalchemy import String, Unicode
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(primary_key=True)
    national_id: Mapped[str] = mapped_column(String(20), unique=True)  # DNI / RUT
    first_name: Mapped[str] = mapped_column(Unicode(50))
    last_name: Mapped[str] = mapped_column(Unicode(50))
    age: Mapped[int]
    country: Mapped[str] = mapped_column(Unicode(100), index=True)
    monthly_income: Mapped[int]


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Unicode(100))
    stock_quantity: Mapped[int]
    origin_country: Mapped[str] = mapped_column(Unicode(100), index=True)
    destination_city: Mapped[str] = mapped_column(Unicode(100))
    sale_price: Mapped[int]


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    # Se guarda el hash, nunca la contraseña real.
    hashed_password: Mapped[str] = mapped_column(String(255))
    is_active: Mapped[bool] = mapped_column(default=True)
    is_superuser: Mapped[bool] = mapped_column(default=False)
