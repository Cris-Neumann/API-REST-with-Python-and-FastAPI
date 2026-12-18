from pydantic import BaseModel, ConfigDict, Field

from app.schemas.common import PaginationParams


class CustomerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    national_id: str
    first_name: str
    last_name: str
    age: int
    country: str
    monthly_income: int


class CustomerQuery(PaginationParams):
    country: str | None = Field(default=None, min_length=1, max_length=100)
