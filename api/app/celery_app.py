"""Celery configuration for the API.

This module configures the Celery client that the API uses to send tasks
to background workers. The API doesn't execute tasks itself - it only
sends them to the Celery workers via Redis.

How it works:
    1. API receives a request that needs background processing
    2. API calls celery_app.send_task("task_name", args=[...])
    3. Celery sends a message to Redis (the message broker)
    4. Celery workers poll Redis, pick up the message, and execute the task
    5. Worker stores the result back in Redis (the result backend)
    6. API can check task status with celery_app.AsyncResult(task_id)

Environment variables:
    REDIS_HOST: Redis server hostname (default: redis)
    REDIS_PORT: Redis server port (default: 6379)
    REDIS_DB: Redis database number for Celery (default: 1)

Task routing:
    Tasks are routed to different queues based on their name:
    - "heavy" queue: heavy_processing (handled by celery-worker-heavy)
    - "batch" queue: batch_process (handled by celery-worker-heavy)
    - "default" queue: all other tasks (handled by celery-worker)
"""
from celery import Celery
import os

# Redis connection details - same Redis instance as caching but different DB number
# Using a separate DB (1 instead of 0) keeps cache and queue data isolated
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_DB = int(os.getenv("REDIS_DB", 1))

# Create the Celery app instance
# broker: Where tasks are sent (Redis acts as a message queue)
# backend: Where task results are stored (Redis stores results for later retrieval)
celery_app = Celery(
    "worker",
    broker=f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}",
    backend=f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}",
)

# Configure Celery behavior
celery_app.conf.update(
    task_serializer="json",          # Tasks are serialized as JSON
    accept_content=["json"],         # Only accept JSON content (security)
    result_serializer="json",        # Results are serialized as JSON
    timezone="UTC",                  # Use UTC for all timestamps
    enable_utc=True,                 # Enable UTC timezone
    task_track_started=True,         # Track when tasks start (for status checks)
    worker_concurrency=4,            # Number of concurrent task workers
    task_acks_late=True,             # Acknowledge tasks after completion (prevents loss on crash)
    # Task routing - directs tasks to specific queues based on their name
    # This allows separating heavy tasks from quick ones
    task_routes={
        "app.tasks.heavy_processing": {"queue": "heavy"},
        "app.tasks.batch_process": {"queue": "batch"},
        "app.tasks.*": {"queue": "default"},
    },
)
