"""Liveness/readiness probes. Unauthenticated and unversioned by design."""

from fastapi import APIRouter
from sqlalchemy import text

from app.api.deps import SessionDep

router = APIRouter(prefix="/health", tags=["health"])


@router.get("/live", summary="The process is up")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready", summary="The API can reach its database")
def ready(session: SessionDep) -> dict[str, str]:
    # A failure raises OperationalError, rendered as 503 by the error handlers.
    session.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
