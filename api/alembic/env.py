import os
from logging.config import fileConfig
from sqlalchemy import engine_from_config, pool
from alembic import context

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Use sync driver for Alembic migrations (async driver is for runtime only)
db_type = os.getenv("DB_TYPE", "sqlite")

if db_type == "postgres":
    base_url = os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:postgres@localhost:5432/items_db")
    sync_url = base_url.replace("postgresql+asyncpg://", "postgresql://")
    config.set_main_option("sqlalchemy.url", sync_url)
else:
    db_path = os.getenv("SQLITE_PATH", "./items.db")
    config.set_main_option("sqlalchemy.url", f"sqlite:///{db_path}")

from app.database import Base
from app.models import Item

target_metadata = Base.metadata


def run_migrations_offline():
    """Run migrations in 'offline' mode.

    Generates SQL script without connecting to the database.
    Useful for generating migration files in CI/CD pipelines.
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    """Run migrations in 'online' mode.

    Connects to the database and applies migrations.
    Uses a sync engine because Alembic doesn't support async drivers natively.
    """
    connectable = engine_from_config(
        config.get_section(config.config_ini_section),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
