"""Database models for the API.

This module defines the SQLAlchemy ORM models that map to database tables.
Each model class represents a table, and each attribute represents a column.

Current models:
    Item - Represents a stored item with metadata (name, description, category, priority)
"""
from sqlalchemy import Column, String, Integer, DateTime, Text
from app.database import Base
from datetime import datetime, timezone


class Item(Base):
    """Represents an item in the database.

    This is the core data model for the API. Items can be created, read,
    updated, and deleted through the API endpoints.

    Attributes:
        id: Unique identifier (UUID string, primary key)
        name: Item name (required, indexed for fast lookups)
        description: Optional detailed description
        category: Optional category for grouping/filtering (indexed)
        priority: Numeric priority level, 0 is default (indexed)
        processing_status: Tracks background task status (pending/processing/completed)
        created_at: UTC timestamp when the item was created
        updated_at: UTC timestamp when the item was last modified

    Example:
        item = Item(
            id="abc-123",
            name="My Item",
            category="urgent",
            priority=5
        )
        session.add(item)
        await session.commit()
    """
    __tablename__ = "items"

    id = Column(String, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    category = Column(String, nullable=True, index=True)
    priority = Column(Integer, default=0, index=True)
    processing_status = Column(String, default="pending")
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> dict:
        """Convert the model instance to a dictionary.

        This is used for JSON serialization in API responses and Redis caching.
        DateTime objects are converted to ISO format strings.

        Returns:
            dict: Dictionary representation of the item with all fields.
        """
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "category": self.category,
            "priority": self.priority,
            "processing_status": self.processing_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
