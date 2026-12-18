from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginationParams


class ProductRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    stock_quantity: int
    origin_country: str
    destination_city: str
    sale_price: int


class ProductQuery(PaginationParams):
    origin_country: str | None = Field(default=None, min_length=1, max_length=100)
