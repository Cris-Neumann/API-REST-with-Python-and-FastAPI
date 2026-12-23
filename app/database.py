"""Conexión a la base de datos (SQL Server o SQLite) y sesión por petición."""

from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends
from sqlalchemy import Select, create_engine, func, select
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

# pool_pre_ping: antes de usar una conexión guardada, comprueba que siga viva.
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """Clase base de todos los modelos (tablas)."""


def get_db() -> Iterator[Session]:
    """Abre una sesión para cada petición y la cierra al terminar."""
    with SessionLocal() as db:
        yield db


# Atajo para pedir la sesión en una ruta: `def ruta(db: DbSession)`.
DbSession = Annotated[Session, Depends(get_db)]


def paginate(db: Session, query: Select, order_by, limit: int, offset: int) -> tuple[list, int]:
    """Devuelve (filas de la página, total de filas). SQL Server exige ORDER BY para paginar."""
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.scalars(query.order_by(order_by).limit(limit).offset(offset)).all()
    return list(rows), total
