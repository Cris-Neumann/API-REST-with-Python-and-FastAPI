from pydantic import BaseModel, ConfigDict, Field

MAX_PAGE_SIZE = 100


class PaginationParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    limit: int = Field(default=50, ge=1, le=MAX_PAGE_SIZE, description="Page size")
    offset: int = Field(default=0, ge=0, description="Number of items to skip")


class Page[T](BaseModel):
    items: list[T]
    total: int
    limit: int
    offset: int


class ProblemDetail(BaseModel):
    """RFC 9457 error body returned with ``application/problem+json``."""

    type: str = "about:blank"
    title: str
    status: int
    detail: str | None = None
    instance: str | None = None
    request_id: str | None = None
