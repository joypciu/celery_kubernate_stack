"""API Version 1 endpoints.

This module defines the v1 API routes. V1 provides basic CRUD operations
for items with name and description fields only.

V1 is the "stable" version - it won't get new fields, but it will continue
to work for existing clients that depend on its interface.

For new features (category, priority, batch operations, filtering), see v2.py.
"""
from fastapi import APIRouter, HTTPException, Query
from app.schemas_v1 import ItemCreate, ItemUpdate, ItemResponse
from app.storage import create_item, get_item, get_all_items, update_item, delete_item
from app.celery_app import celery_app
import uuid

router = APIRouter(prefix="/api/v1", tags=["v1"])


@router.post("/items", response_model=ItemResponse, status_code=201)
async def create_item_endpoint(item: ItemCreate):
    """Create a new item.

    Generates a unique ID, saves to the database, caches in Redis,
    and triggers a background Celery task for async processing.
    """
    item_id = str(uuid.uuid4())
    created = await create_item(item_id, item.name, item.description)
    celery_app.send_task("app.tasks.process_new_item", args=[item_id, item.name])
    return created


@router.get("/items", response_model=list[ItemResponse])
async def list_items(
    skip: int = Query(0, ge=0, description="Number of items to skip"),
    limit: int = Query(50, ge=1, le=100, description="Max items to return"),
):
    """List items with pagination.

    Returns items ordered by creation date (newest first).
    Results are cached in Redis for 5 minutes.
    """
    items, _ = await get_all_items(skip=skip, limit=limit)
    return items


@router.get("/items/{item_id}", response_model=ItemResponse)
async def get_item_endpoint(item_id: str):
    """Get a single item by ID.

    Checks Redis cache first for fast response.
    Falls back to database on cache miss.
    """
    item = await get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.put("/items/{item_id}", response_model=ItemResponse)
async def update_item_endpoint(item_id: str, item: ItemUpdate):
    """Update an existing item.

    Only provided fields are updated (partial update).
    Triggers a background Celery task for async processing.
    """
    updated = await update_item(item_id, name=item.name, description=item.description)
    if not updated:
        raise HTTPException(status_code=404, detail="Item not found")
    celery_app.send_task("app.tasks.process_updated_item", args=[item_id])
    return updated


@router.delete("/items/{item_id}", status_code=204)
async def delete_item_endpoint(item_id: str):
    """Delete an item.

    Returns 204 No Content on success.
    Returns 404 if the item doesn't exist.
    Triggers a background Celery task for async cleanup.
    """
    deleted = await delete_item(item_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Item not found")
    celery_app.send_task("app.tasks.process_deleted_item", args=[item_id])
    return None


@router.post("/items/{item_id}/process", status_code=202)
async def trigger_background_processing(item_id: str):
    """Trigger heavy background processing for an item.

    Returns immediately with a task ID. Use GET /tasks/{task_id}
    to check the processing status.
    """
    item = await get_item(item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    task = celery_app.send_task("app.tasks.heavy_processing", args=[item_id, item["name"], 0])
    return {"task_id": task.id, "status": "processing"}


@router.get("/tasks/{task_id}")
async def get_task_status(task_id: str):
    """Check the status of a background task.

    Returns:
        task_id: The task identifier
        status: PENDING, STARTED, SUCCESS, FAILURE, or RETRY
        result: The task result (only if status is SUCCESS)
    """
    result = celery_app.AsyncResult(task_id)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None,
    }
