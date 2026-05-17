"""Database configuration for the API.

This module sets up the SQLAlchemy async engine and session factory.
It supports both SQLite (default) and PostgreSQL via environment variables.

Environment variables:
    DB_TYPE: 'sqlite' (default) or 'postgres'
    DATABASE_URL: Full connection string (overrides defaults)
    SQLITE_PATH: Path to SQLite database file (default: /app/data/items.db)

Example usage:
    from app.database import async_session

    async with async_session() as session:
        result = await session.execute(select(Item))
        items = result.scalars().all()
"""
import os
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

# Determine database type from environment (defaults to SQLite for zero-config setup)
DB_TYPE = os.getenv("DB_TYPE", "sqlite")

if DB_TYPE == "postgres":
    # PostgreSQL connection - requires asyncpg driver
    # Format: postgresql+asyncpg://user:password@host:port/database
    DB_URL = os.getenv(
        "DATABASE_URL",
        "postgresql+asyncpg://postgres:postgres@postgres:5432/items_db",
    )
else:
    # SQLite connection - file-based, no server needed
    # The path defaults to /app/data/ which is mounted as a volume in production
    db_path = os.getenv("SQLITE_PATH", "/app/data/items.db")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    DB_URL = os.getenv("DATABASE_URL", f"sqlite+aiosqlite:///{db_path}")

# Create the async engine - the core connection to the database
# pool_pre_ping=True tests connections before use to handle dropped connections
engine = create_async_engine(DB_URL, echo=False, pool_pre_ping=True)

# Session factory - creates database sessions for each request
# expire_on_commit=False keeps object attributes accessible after commit
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models.

    All model classes should inherit from this instead of directly from
    DeclarativeBase. This allows Alembic to track all models for migrations.

    Example:
        class MyModel(Base):
            __tablename__ = "my_table"
            id = Column(Integer, primary_key=True)
    """
    pass
