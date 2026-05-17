"""Celery background tasks.

This module defines all background tasks that Celery workers execute.
Tasks are triggered by the API but run in separate worker processes,
so they don't block API responses.

Task queues:
    - default: Quick tasks (process_new_item, process_updated_item, etc.)
    - heavy: Long-running tasks (heavy_processing)
    - batch: Bulk operations (batch_process)

How tasks work:
    1. API calls celery_app.send_task("app.tasks.task_name", args=[...])
    2. Task message is sent to Redis (the broker)
    3. Worker picks up the message and executes the function
    4. Result is stored back in Redis (the backend)
    5. API can check status with celery_app.AsyncResult(task_id)

Important: Task names use the "app.tasks.*" prefix to match what the API sends.
This is set explicitly via the name= parameter in each @celery_app.task decorator.
"""
from celery_app import celery_app
import time
import logging

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="app.tasks.heavy_processing", max_retries=3)
def heavy_processing(self, item_id: str, item_name: str, priority: int = 0) -> dict:
    """Simulate heavy/long-running data processing.

    This task represents work that would take too long to do during
    an API request (e.g., generating reports, processing images, ML inference).

    Args:
        item_id: The ID of the item being processed.
        item_name: The name of the item (for logging).
        priority: Higher priority = longer simulated processing time.

    Returns:
        dict: Processing result with status and metadata.

    Retry behavior:
        On failure, retries up to 3 times with 5-second delays.
    """
    logger.info(f"Starting heavy processing for item {item_id} with priority {priority}")
    try:
        # Simulate work that takes time (higher priority = more work)
        time.sleep(2 + priority)
        result = {
            "item_id": item_id,
            "item_name": item_name,
            "status": "completed",
            "processed_data": f"Processed {item_name} with priority {priority}",
            "timestamp": time.time(),
        }
        logger.info(f"Completed heavy processing for item {item_id}")
        return result
    except Exception as exc:
        logger.error(f"Error processing item {item_id}: {exc}")
        raise self.retry(exc=exc, countdown=5)


@celery_app.task(name="app.tasks.process_new_item")
def process_new_item(item_id: str, item_name: str, priority: int = 0) -> dict:
    """Process a newly created item in the background.

    Triggered automatically when an item is created via the API.
    Could be used for: sending notifications, indexing for search, etc.
    """
    logger.info(f"Processing new item: {item_id} - {item_name}")
    time.sleep(1)
    return {
        "item_id": item_id,
        "action": "new_item_processed",
        "priority": priority,
        "timestamp": time.time(),
    }


@celery_app.task(name="app.tasks.process_updated_item")
def process_updated_item(item_id: str) -> dict:
    """Process an updated item in the background.

    Triggered automatically when an item is updated via the API.
    Could be used for: cache invalidation, audit logging, etc.
    """
    logger.info(f"Processing updated item: {item_id}")
    time.sleep(0.5)
    return {
        "item_id": item_id,
        "action": "updated_item_processed",
        "timestamp": time.time(),
    }


@celery_app.task(name="app.tasks.process_deleted_item")
def process_deleted_item(item_id: str) -> dict:
    """Process a deleted item in the background.

    Triggered automatically when an item is deleted via the API.
    Could be used for: cleanup, audit logging, notifications, etc.
    """
    logger.info(f"Processing deleted item: {item_id}")
    time.sleep(0.5)
    return {
        "item_id": item_id,
        "action": "deleted_item_processed",
        "timestamp": time.time(),
    }


@celery_app.task(bind=True, name="app.tasks.batch_process", max_retries=2)
def batch_process(self, items: list) -> dict:
    """Process multiple items in a single batch.

    Used for bulk operations where processing items together is more
    efficient than processing them individually.

    Args:
        items: List of item dictionaries to process.

    Returns:
        dict: Summary of batch processing results.

    Retry behavior:
        On failure, retries up to 2 times with 3-second delays.
    """
    logger.info(f"Starting batch processing for {len(items)} items")
    results = []
    for item in items:
        try:
            time.sleep(0.5)
            results.append({
                "item_id": item.get("id"),
                "status": "processed",
            })
        except Exception as exc:
            logger.error(f"Error in batch processing: {exc}")
            raise self.retry(exc=exc, countdown=3)
    return {
        "total": len(items),
        "processed": len(results),
        "results": results,
        "timestamp": time.time(),
    }


@celery_app.task(name="app.tasks.concurrent_task_generator")
def concurrent_task_generator(count: int = 5) -> dict:
    """Generate multiple heavy processing tasks concurrently.

    This is a meta-task that spawns other tasks. Useful for load testing
    or triggering bulk processing from a single API call.

    Args:
        count: Number of heavy_processing tasks to spawn.

    Returns:
        dict: List of spawned task IDs for tracking.
    """
    logger.info(f"Generating {count} concurrent tasks")
    task_ids = []
    for i in range(count):
        task = heavy_processing.delay(f"gen-{i}", f"Generated Item {i}", i % 3)
        task_ids.append(task.id)
    return {
        "generated_tasks": count,
        "task_ids": task_ids,
        "timestamp": time.time(),
    }
