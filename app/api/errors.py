"""Exception handlers that render every error as RFC 9457 ``application/problem+json``."""

import logging
from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppError, AuthenticationError
from app.core.logging import request_id_ctx

logger = logging.getLogger(__name__)

PROBLEM_JSON = "application/problem+json"
COMMON_ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    401: {"description": "Missing or invalid token", "content": {PROBLEM_JSON: {}}},
    422: {"description": "Invalid request parameters", "content": {PROBLEM_JSON: {}}},
}


def problem_response(
    request: Request,
    status_code: int,
    detail: str | None = None,
    headers: Mapping[str, str] | None = None,
    **extra: Any,
) -> JSONResponse:
    body = {
        "type": "about:blank",
        "title": HTTPStatus(status_code).phrase,
        "status": status_code,
        "detail": detail,
        "instance": request.url.path,
        "request_id": request_id_ctx.get(),
        **extra,
    }
    return JSONResponse(
        jsonable_encoder(body), status_code=status_code, headers=headers, media_type=PROBLEM_JSON
    )


async def _app_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, AppError)  # noqa: S101 - narrows the type for mypy
    headers = {"WWW-Authenticate": "Bearer"} if isinstance(exc, AuthenticationError) else None
    return problem_response(request, exc.status_code, exc.detail, headers=headers)


async def _http_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)  # noqa: S101
    return problem_response(request, exc.status_code, str(exc.detail), headers=exc.headers)


async def _validation_error(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)  # noqa: S101
    errors = [{"loc": err["loc"], "msg": err["msg"], "type": err["type"]} for err in exc.errors()]
    return problem_response(request, 422, "Request validation failed", errors=errors)


async def _database_unavailable(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Database unavailable")
    return problem_response(request, 503, "The database is temporarily unavailable")


def unhandled_error_response(request: Request) -> JSONResponse:
    """Used by the request middleware, so 500s still carry the request id (no stack traces)."""
    logger.exception("Unhandled error")
    return problem_response(request, 500, "An unexpected error occurred")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(OperationalError, _database_unavailable)
