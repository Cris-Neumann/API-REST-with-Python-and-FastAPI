"""Prepara la base de datos con un solo comando: python -m scripts.setup_db

1. En SQL Server, crea la base de datos si no existe.
2. Crea las tablas que falten a partir de app/models.py.
3. Carga datos de ejemplo (solo si las tablas están vacías). Nunca en production.
"""

from sqlalchemy import create_engine, make_url, select, text

from app.config import settings
from app.database import Base, SessionLocal, engine
from app.models import Customer, Product, User
from app.security import hash_password

CUSTOMERS = [
    ("43986759", "Juan", "Perez", 45, "Chile", 2_300_000),
    ("35310078", "María", "González", 53, "Perú", 1_250_000),
    ("47790587", "Fernando", "Frei", 37, "Chile", 8_000_000),
    ("44354488", "María", "Ulloa", 28, "Argentina", 750_000),
    ("49468628", "Luis", "Vidal", 44, "Chile", 180_000),
    ("36427593", "Josefa", "Larraín", 22, "Chile", 350_000),
]

PRODUCTS = [
    ("martillo", 360, "China", "Santiago", 90_000),
    ("sierra", 400, "China", "Santiago", 450_000),
    ("papel mural", 150, "India", "Rancagua", 22_000),
    ("tijeras", 2_100, "China", "Valparaíso", 7_600),
    ("pintura", 160, "Singapur", "Santiago", 14_000),
]

# (email, activo, superusuario)
USERS = [
    ("admin@example.com", True, True),
    ("analyst@example.com", True, False),
    ("disabled@example.com", False, False),
]


def create_database_if_missing() -> None:
    url = make_url(settings.database_url)
    if url.get_backend_name() != "mssql":
        return  # SQLite crea el archivo solo
    master = create_engine(url.set(database="master"), isolation_level="AUTOCOMMIT")
    with master.connect() as conn:
        conn.execute(
            text(
                "IF DB_ID(:name) IS NULL "
                "BEGIN DECLARE @sql nvarchar(max) = N'CREATE DATABASE ' + QUOTENAME(:name); "
                "EXEC(@sql); END"
            ),
            {"name": url.database},
        )
    master.dispose()


def load_sample_data(password: str) -> None:
    with SessionLocal() as db:
        if db.scalar(select(Customer.id).limit(1)) is None:
            db.add_all(
                Customer(
                    national_id=nid,
                    first_name=first,
                    last_name=last,
                    age=age,
                    country=country,
                    monthly_income=income,
                )
                for nid, first, last, age, country, income in CUSTOMERS
            )
        if db.scalar(select(Product.id).limit(1)) is None:
            db.add_all(
                Product(
                    name=name,
                    stock_quantity=stock,
                    origin_country=origin,
                    destination_city=city,
                    sale_price=price,
                )
                for name, stock, origin, city, price in PRODUCTS
            )
        for email, active, superuser in USERS:
            if db.scalar(select(User.id).where(User.email == email)) is None:
                db.add(
                    User(
                        email=email,
                        hashed_password=hash_password(password),
                        is_active=active,
                        is_superuser=superuser,
                    )
                )
        db.commit()


def main() -> None:
    create_database_if_missing()
    Base.metadata.create_all(engine)
    print("Tables ready.")

    if settings.environment == "production":
        print("Production: sample data skipped.")
        return
    if not settings.seed_user_password or len(settings.seed_user_password) < 12:
        raise SystemExit("Set SEED_USER_PASSWORD in .env (at least 12 characters).")
    load_sample_data(settings.seed_user_password)
    print("Sample data loaded. Users:", ", ".join(email for email, *_ in USERS))


if __name__ == "__main__":
    main()
