"""Pydantic schemas for API Version 1.

These schemas define the shape of request and response data for v1 endpoints.
Pydantic validates incoming data and generates OpenAPI documentation automatically.

Schema hierarchy:
    ItemBase (name, description)
    ├── ItemCreate (inherits ItemBase - used for POST requests)
    └── ItemResponse (inherits ItemBase + adds id, timestamps, etc.)

    ItemUpdate (separate - all fields optional for partial updates)

V1 vs V2:
    V1 schemas only have name and description.
    V2 schemas add category and priority fields.
    ItemResponse is the same in both versions (includes all fields).
"""
from pydantic import BaseModel
from typing import Optional


class ItemBase(BaseModel):
    """Base fields shared across item schemas.

    Attributes:
        name: Item name (required, any non-empty string)
        description: Optional detailed description
    """
    name: str
    description: Optional[str] = None


class ItemCreate(ItemBase):
    """Schema for creating a new item (POST /api/v1/items).

    Inherits name and description from ItemBase.
    All fields are required except description.
    """
    pass


class ItemUpdate(BaseModel):
    """Schema for updating an existing item (PUT /api/v1/items/{id}).

    All fields are optional - only provided fields will be updated.
    This enables partial updates (e.g., update just the name).
    """
    name: Optional[str] = None
    description: Optional[str] = None


class ItemResponse(ItemBase):
    """Schema for item responses (all GET endpoints).

    Includes all fields from the database model.
    Used for both single item and list responses.

    Attributes:
        id: Unique identifier (UUID)
        name: Item name
        description: Optional description
        category: Item category (v2 field, null in v1 responses)
        priority: Priority level (v2 field, 0 in v1 responses)
        processing_status: Background task status
        created_at: Creation timestamp (ISO format)
        updated_at: Last update timestamp (ISO format)
    """
    id: str
    created_at: str
    updated_at: str
    category: Optional[str] = None
    priority: int = 0
    processing_status: str = "pending"

    class Config:
        from_attributes = True
