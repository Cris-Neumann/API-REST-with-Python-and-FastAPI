"""Create the configured SQL Server database if it does not exist.

Usage: ``uv run python -m scripts.create_database``
"""

from sqlalchemy import create_engine, text

from app.core.config import get_settings


def main() -> None:
    url = get_settings().sqlalchemy_database_url
    if url.get_backend_name() != "mssql":
        print(f"Nothing to do for backend '{url.get_backend_name()}'.")
        return
    if not url.database:
        raise SystemExit("The database URL has no database name.")

    engine = create_engine(url.set(database="master"), isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        connection.execute(
            text(
                "IF DB_ID(:name) IS NULL "
                "BEGIN DECLARE @sql nvarchar(max) = N'CREATE DATABASE ' + QUOTENAME(:name); "
                "EXEC(@sql); END"
            ),
            {"name": url.database},
        )
    engine.dispose()
    print(f"Database '{url.database}' is ready.")


if __name__ == "__main__":
    main()
