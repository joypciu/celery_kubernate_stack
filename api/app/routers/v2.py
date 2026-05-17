"""API Version 2 endpoints.

This module defines the v2 API routes. V2 extends v1 with:
- Category and priority fields for items
- Filtering by category and priority
- Batch creation (multiple items in one request)
- Enhanced background processing with priority support

V2 is backward compatible - all v1 endpoints still work.
New clients should use v2, existing v1 clients continue to function.
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from app.schemas_v2 import ItemCreate, ItemUpdate, ItemResponse
from app.storage import create_item, get_item, get_all_items, update_item, delete_item
from app.celery_app import celery_app
import uuid

router = APIRouter(prefix="/api/v2", tags=["v2"])


@router.post("/items", response_model=ItemResponse, status_code=201)
async def create_item_endpoint(item: ItemCreate):
    """Create a new item with category and priority.

    V2 adds category (string) and priority (integer) fields for
    better organization and task prioritization.
    """
    item_id = str(uuid.uuid4())
    created = await create_item(item_id, item.name, item.description, category=item.category, priority=item.priority)
    celery_app.send_task("app.tasks.process_new_item", args=[item_id, item.name, item.priority])
    return created


@router.get("/items", response_model=list[ItemResponse])
async def list_items(
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(50, ge=1, le=100, description="Max items to return"),
    category: Optional[str] = Query(None, description="Filter by category"),
    priority: Optional[int] = Query(None, description="Filter by priority"),
):
    """List items with pagination and optional filters.

    Filter parameters are applied at the database level (not in Python)
    for efficiency. Results are cached per filter combination.

    Examples:
        /api/v2/items                    - All items (paginated)
        /api/v2/items?category=urgent    - Only urgent items
        /api/v2/items?priority=5         - Only priority 5 items
        /api/v2/items?category=urgent&priority=5 - Both filters
    """
    items, _ = await get_all_items(skip=skip, limit=limit, category=category, priority=priority)
    return items


@router.get("/items/{item_id}", response_model=ItemResponse)
async def get_item_endpoint(item_id: str):
    """Get a single item by ID (same as v1 but returns v2 fields)."""
    item = await get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.put("/items/{item_id}", response_model=ItemResponse)
async def update_item_endpoint(item_id: str, item: ItemUpdate):
    """Update an existing item with v2 fields.

    Supports partial updates - only provided fields are changed.
    """
    updated = await update_item(item_id, name=item.name, description=item.description, category=item.category, priority=item.priority)
    if not updated:
        raise HTTPException(status_code=404, detail="Item not found")
    celery_app.send_task("app.tasks.process_updated_item", args=[item_id])
    return updated


@router.delete("/items/{item_id}", status_code=204)
async def delete_item_endpoint(item_id: str):
    """Delete an item (same behavior as v1)."""
    deleted = await delete_item(item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Item not found")
    celery_app.send_task("app.tasks.process_deleted_item", args=[item_id])
    return None


@router.post("/items/{item_id}/process", status_code=202)
async def trigger_background_processing(item_id: str):
    """Trigger heavy background processing with priority support.

    V2 passes the item's priority to the worker, which can use it
    to adjust processing time or resource allocation.
    """
    item = await get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    task = celery_app.send_task("app.tasks.heavy_processing", args=[item_id, item["name"], item.get("priority", 0)])
    return {"task_id": task.id, "status": "processing"}


@router.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    """Check the status of a background task (same as v1)."""
    result = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None,
    }


@router.post("/items/batch", status_code=201)
async def create_batch_items(items: list[ItemCreate]):
    """Create multiple items in a single request.

    Each item is processed individually (not in a database transaction).
    If one item fails, previously created items are not rolled back.

    Use case: Bulk import, data migration, or creating related items.
    """
    created = []
    for item in items:
        item_id = str(uuid.uuid4())
        new_item = await create_item(item_id, item.name, item.description, category=item.category, priority=item.priority)
        celery_app.send_task("app.tasks.process_new_item", args=[item_id, item.name, item.priority])
        created.append(new_item)
    return created
