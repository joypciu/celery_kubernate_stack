"""Pydantic schemas for API Version 2.

These schemas extend v1 with additional fields:
- category: Group items for filtering (e.g., "urgent", "low-priority")
- priority: Numeric priority level (0 = default, higher = more important)

V2 is backward compatible - v1 clients still work with v1 schemas.
New clients should use v2 endpoints to access the new fields.

Schema hierarchy:
    ItemBase (name, description, category, priority)
    ├── ItemCreate (inherits ItemBase - used for POST requests)
    └── ItemResponse (inherits ItemBase + adds id, timestamps, etc.)

    ItemUpdate (all fields optional for partial updates)
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ItemBase(BaseModel):
    """Base fields for v2 items.

    Extends v1 ItemBase with category and priority fields.

    Attributes:
        name: Item name (required)
        description: Optional detailed description
        category: Optional category for grouping/filtering
        priority: Numeric priority (0 = default, higher = more important)
    """
    name: str
    description: Optional[str] = None
    category: Optional[str] = None
    priority: int = 0


class ItemCreate(ItemBase):
    """Schema for creating a new item (POST /api/v2/items).

    All fields from ItemBase are available. Name is required,
    others have defaults.
    """
    pass


class ItemUpdate(BaseModel):
    """Schema for updating an existing item (PUT /api/v2/items/{id}).

    All fields are optional - only provided fields will be updated.
    Supports updating category and priority independently.
    """
    name: Optional[str] = None
    description: Optional[str] = None
    category: Optional[str] = None
    priority: Optional[int] = None


class ItemResponse(ItemBase):
    """Schema for item responses (all GET endpoints in v2).

    Includes all database fields including timestamps and processing status.

    Attributes:
        id: Unique identifier (UUID)
        name: Item name
        description: Optional description
        category: Item category
        priority: Priority level
        processing_status: Background task status (pending/processing/completed)
        created_at: Creation timestamp (ISO format)
        updated_at: Last update timestamp (ISO format)
    """
    id: str
    created_at: str
    updated_at: str
    processing_status: str = "pending"

    class Config:
        from_attributes = True
