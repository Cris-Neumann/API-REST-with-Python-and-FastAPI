"""Punto de entrada. Arranca con: uvicorn app.main:app --reload

Recorrido de una petición, por ejemplo GET /api/v1/customers:
  main.py -> routers/customers.py -> security.py (¿token válido?)
          -> cache.py (¿está en Redis?) -> database.py + models.py (consulta SQL)
          -> schemas.py (forma del JSON) -> respuesta al cliente
"""

import logging

from fastapi import FastAPI, Response, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.database import DbSession
from app.routers import auth, customers, products

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="Customers & Products API",
    version="2.0.0",
    description="Clientes y productos sobre SQL Server, con login JWT y caché Redis opcional.",
)

# Todas las rutas de datos cuelgan de /api/v1 (si algún día cambian, se crea /api/v2).
app.include_router(auth.router, prefix="/api/v1")
app.include_router(customers.router, prefix="/api/v1")
app.include_router(products.router, prefix="/api/v1")


@app.get("/health", tags=["health"])
def health(db: DbSession, response: Response) -> dict[str, str]:
    """Comprueba que la API está viva y puede hablar con la base de datos."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"status": "error", "database": "unreachable"}
    return {"status": "ok", "database": "ok"}
