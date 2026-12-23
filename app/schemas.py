"""Forma del JSON que devuelve la API (esquemas de Pydantic).

from_attributes=True permite construirlos directamente desde un modelo de SQLAlchemy.
"""

from pydantic import BaseModel, ConfigDict


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    national_id: str
    first_name: str
    last_name: str
    age: int
    country: str
    monthly_income: int


class ProductOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    stock_quantity: int
    origin_country: str
    destination_city: str
    sale_price: int


class UserOut(BaseModel):
    """Datos públicos del usuario: nunca incluye la contraseña."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    is_active: bool
    is_superuser: bool


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Page[T](BaseModel):
    """Respuesta paginada: una página de resultados más el total."""

    items: list[T]
    total: int
    limit: int
    offset: int
