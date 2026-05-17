"""Storage layer for the API.

This module handles all database operations (CRUD) and Redis caching.
It acts as the single point of access to data, so the routers don't
need to know about database queries or cache logic.

Architecture:
    Router -> Storage -> Database (SQLite/PostgreSQL)
                     -> Redis (cache)

Cache strategy:
    - Read-through cache: Check Redis first, fall back to DB on miss
    - Write-through cache: Write to DB, then update Redis
    - Cache invalidation: Delete affected cache entries on write
    - TTL: 5 minutes (300 seconds) for all cached entries

Environment variables:
    REDIS_HOST: Redis server hostname (default: redis)
    REDIS_PORT: Redis server port (default: 6379)
    REDIS_DB: Redis database number for caching (default: 0)
"""
import redis
import json
import os
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.database import async_session
from app.models import Item

# Redis connection configuration
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))
REDIS_DB = int(os.getenv("REDIS_DB", 0))

# Global Redis client - shared across all requests
# decode_responses=True returns strings instead of bytes
redis_client = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, db=REDIS_DB, decode_responses=True)


def now_iso() -> str:
    """Get the current UTC time as an ISO format string.

    Returns:
        str: Current UTC time in ISO 8601 format (e.g., "2024-01-15T10:30:00+00:00")
    """
    return datetime.now(timezone.utc).isoformat()


def get_cache(key: str) -> Optional[Any]:
    """Retrieve a value from Redis cache.

    Args:
        key: The cache key to look up.

    Returns:
        The cached value (deserialized from JSON), or None if not found or error.
    """
    try:
        data = redis_client.get(key)
        return json.loads(data) if data else None
    except Exception:
        # Cache failures should never break the API - just return None and hit the DB
        return None


def set_cache(key: str, value: Any, ttl: int = 300) -> None:
    """Store a value in Redis cache with a time-to-live.

    Args:
        key: The cache key to store under.
        value: The value to cache (will be serialized to JSON).
        ttl: Time to live in seconds (default: 300 = 5 minutes).
    """
    try:
        # setex = SET with EXpiry - atomically sets value and expiration
        redis_client.setex(key, ttl, json.dumps(value, default=str))
    except Exception:
        # Cache failures should never break the API
        pass


def invalidate_cache(key: str) -> None:
    """Remove a specific key from the cache.

    Called after create/update/delete operations to ensure stale data
    isn't served from the cache.

    Args:
        key: The cache key to delete.
    """
    try:
        redis_client.delete(key)
    except Exception:
        pass


async def create_item(item_id: str, name: str, description: Optional[str] = None, **extra) -> Dict[str, Any]:
    """Create a new item in the database and cache it.

    Args:
        item_id: Unique identifier for the item (usually a UUID).
        name: Item name (required).
        description: Optional description text.
        **extra: Additional fields like category and priority (v2 only).

    Returns:
        dict: The created item as a dictionary.
    """
    async with async_session() as session:
        item = Item(
            id=item_id,
            name=name,
            description=description,
            category=extra.get("category"),
            priority=extra.get("priority", 0),
        )
        session.add(item)
        await session.commit()
        await session.refresh(item)
        result = item.to_dict()
    # Cache the new item and invalidate the list cache (since the list changed)
    set_cache(f"item:{item_id}", result)
    invalidate_cache("items:list")
    return result


async def get_item(item_id: str) -> Optional[Dict[str, Any]]:
    """Get a single item by ID, checking cache first.

    Args:
        item_id: The unique identifier of the item.

    Returns:
        dict: The item as a dictionary, or None if not found.
    """
    # Check cache first (fast - in-memory)
    cached = get_cache(f"item:{item_id}")
    if cached:
        return cached
    # Cache miss - query the database
    async with async_session() as session:
        result = await session.execute(select(Item).where(Item.id == item_id))
        item = result.scalar_one_or_none()
    if item:
        data = item.to_dict()
        set_cache(f"item:{item_id}", data)  # Cache for next time
        return data
    return None


async def get_all_items(
    skip: int = 0,
    limit: int = 50,
    category: Optional[str] = None,
    priority: Optional[int] = None,
) -> tuple[list[Dict[str, Any]], int]:
    """Get a paginated list of items with optional filters.

    Uses database-level filtering and pagination for efficiency.
    Results are cached with a key that includes all filter parameters.

    Args:
        skip: Number of items to skip (for pagination).
        limit: Maximum number of items to return (max 100).
        category: Optional filter - only return items with this category.
        priority: Optional filter - only return items with this priority.

    Returns:
        tuple: (list of items as dicts, total count matching filters)
    """
    # Cache key includes all parameters so filtered results are cached separately
    cache_key = f"items:list:{skip}:{limit}:{category}:{priority}"
    cached = get_cache(cache_key)
    if cached:
        return cached["items"], cached["total"]

    async with async_session() as session:
        # Build the query with optional filters
        query = select(Item)
        count_query = select(func.count()).select_from(Item)

        if category:
            query = query.where(Item.category == category)
            count_query = count_query.where(Item.category == category)
        if priority is not None:
            query = query.where(Item.priority == priority)
            count_query = count_query.where(Item.priority == priority)

        # Get total count (for pagination metadata)
        total_result = await session.execute(count_query)
        total = total_result.scalar()

        # Apply pagination and ordering (newest first)
        query = query.offset(skip).limit(limit).order_by(Item.created_at.desc())
        result = await session.execute(query)
        items = [item.to_dict() for item in result.scalars().all()]

    data = {"items": items, "total": total}
    set_cache(cache_key, data)
    return items, total


async def update_item(item_id: str, **updates) -> Optional[Dict[str, Any]]:
    """Update an existing item and refresh its cache.

    Only non-None values are updated. This means you can update
    individual fields without affecting others.

    Args:
        item_id: The unique identifier of the item to update.
        **updates: Fields to update (name, description, category, priority).

    Returns:
        dict: The updated item as a dictionary, or None if not found.
    """
    async with async_session() as session:
        result = await session.execute(select(Item).where(Item.id == item_id))
        item = result.scalar_one_or_none()
        if not item:
            return None
        # Filter out None values so we don't overwrite fields with null
        updates = {k: v for k, v in updates.items() if v is not None}
        for key, value in updates.items():
            setattr(item, key, value)
        item.updated_at = datetime.now(timezone.utc)
        await session.commit()
        await session.refresh(item)
        data = item.to_dict()
    # Update the item cache and invalidate all list caches (filters may have changed)
    set_cache(f"item:{item_id}", data)
    invalidate_pattern("items:list:*")
    return data


async def delete_item(item_id: str) -> bool:
    """Delete an item and remove it from cache.

    Args:
        item_id: The unique identifier of the item to delete.

    Returns:
        bool: True if the item was deleted, False if it didn't exist.
    """
    async with async_session() as session:
        result = await session.execute(delete(Item).where(Item.id == item_id))
        await session.commit()
        deleted = result.rowcount > 0
    if deleted:
        invalidate_cache(f"item:{item_id}")
        invalidate_pattern("items:list:*")
    return deleted


def invalidate_pattern(pattern: str) -> None:
    """Delete all cache keys matching a pattern.

    Used to invalidate list caches when any item changes.
    Uses SCAN instead of KEYS to avoid blocking Redis on large datasets.

    Args:
        pattern: Redis glob pattern to match (e.g., "items:list:*").
    """
    try:
        cursor = redis_client.scan_iter(match=pattern)
        for key in cursor:
            redis_client.delete(key)
    except Exception:
        pass
