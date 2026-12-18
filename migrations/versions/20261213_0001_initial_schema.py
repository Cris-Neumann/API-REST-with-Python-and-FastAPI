"""Initial schema: customers, products and users.

Replaces the former sql_scripts/create_tables.sql and Base.metadata.create_all().

Revision ID: 0001
Revises:
Create Date: 2026-12-13
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("national_id", sa.String(length=20), nullable=False),
        sa.Column("first_name", sa.Unicode(length=50), nullable=False),
        sa.Column("last_name", sa.Unicode(length=50), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("country", sa.Unicode(length=100), nullable=False),
        sa.Column("monthly_income", sa.Integer(), nullable=False),
        sa.CheckConstraint("age >= 0 AND age <= 150", name=op.f("ck_customers_age_range")),
        sa.CheckConstraint(
            "monthly_income >= 0", name=op.f("ck_customers_monthly_income_non_negative")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_customers")),
        sa.UniqueConstraint("national_id", name=op.f("uq_customers_national_id")),
    )
    op.create_index(op.f("ix_customers_country"), "customers", ["country"])

    op.create_table(
        "products",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.Unicode(length=100), nullable=False),
        sa.Column("stock_quantity", sa.Integer(), nullable=False),
        sa.Column("origin_country", sa.Unicode(length=100), nullable=False),
        sa.Column("destination_city", sa.Unicode(length=100), nullable=False),
        sa.Column("sale_price", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "stock_quantity >= 0", name=op.f("ck_products_stock_quantity_non_negative")
        ),
        sa.CheckConstraint("sale_price >= 0", name=op.f("ck_products_sale_price_non_negative")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_products")),
    )
    op.create_index(op.f("ix_products_origin_country"), "products", ["origin_country"])

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_superuser", sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )


def downgrade() -> None:
    op.drop_table("users")
    op.drop_index(op.f("ix_products_origin_country"), table_name="products")
    op.drop_table("products")
    op.drop_index(op.f("ix_customers_country"), table_name="customers")
    op.drop_table("customers")
