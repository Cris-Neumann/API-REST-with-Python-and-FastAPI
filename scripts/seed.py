"""Load sample data for local development (idempotent). Refuses to run in production.

Usage: ``uv run python -m scripts.seed`` (after ``uv run alembic upgrade head``).
Every seeded user gets the password from SEED_USER_PASSWORD (environment or .env, min 12 chars).
"""

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.db.session import get_session_factory
from app.models import Customer, Product, User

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


class SeedSettings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    seed_user_password: SecretStr = Field(min_length=12)


# (email, is_active, is_superuser)
USERS = [
    ("admin@example.com", True, True),
    ("analyst@example.com", True, False),
    ("disabled@example.com", False, False),
]


def seed(session: Session, password: str) -> None:
    if session.scalar(select(Customer.id).limit(1)) is None:
        session.add_all(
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
    if session.scalar(select(Product.id).limit(1)) is None:
        session.add_all(
            Product(
                name=name,
                stock_quantity=stock,
                origin_country=origin,
                destination_city=city,
                sale_price=price,
            )
            for name, stock, origin, city, price in PRODUCTS
        )
    for email, is_active, is_superuser in USERS:
        if session.scalar(select(User.id).where(User.email == email)) is None:
            session.add(
                User(
                    email=email,
                    hashed_password=hash_password(password),
                    is_active=is_active,
                    is_superuser=is_superuser,
                )
            )
    session.commit()


def main() -> None:
    if get_settings().environment == "production":
        raise SystemExit("Refusing to seed sample data in production.")
    password = SeedSettings().seed_user_password.get_secret_value()
    with get_session_factory()() as session:
        seed(session, password)
    print("Sample data loaded. Users:", ", ".join(email for email, *_ in USERS))


if __name__ == "__main__":
    main()
