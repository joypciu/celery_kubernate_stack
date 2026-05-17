"""Celery application configuration for workers.

This module creates the Celery app instance that workers use to execute
background tasks. It must match the API's celery_app.py configuration
so that tasks sent by the API are understood by the workers.

Key concepts:
    - broker: Redis queue where the API sends task messages
    - backend: Redis where workers store task results
    - task_routes: Directs tasks to specific queues based on name
    - worker_concurrency: Number of tasks a worker can process simultaneously

Queue architecture:
    default queue: Quick tasks (processed by celery-worker with 4 concurrency)
    heavy queue: Long-running tasks (processed by celery-worker-heavy with 2 concurrency)
    batch queue: Bulk operations (processed by celery-worker-heavy with 2 concurrency)

Environment variables:
    REDIS_HOST: Redis server hostname (default: redis)
    REDIS_PORT: Redis server port (default: 6379)
    REDIS_DB: Redis database number for Celery (default: 1)
"""
from celery import Celery
import os

# Redis connection - same Redis as caching but different DB number (1 vs 0)
# This keeps cache data and task queue data isolated
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = os.getenv("REDIS_PORT", "6379")
REDIS_DB = int(os.getenv("REDIS_DB", 1))

# Create the Celery app instance
# The name "worker" identifies this application in logs and monitoring
celery_app = Celery(
    "worker",
    broker=f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}",
    backend=f"redis://{REDIS_HOST}:{REDIS_PORT}/{REDIS_DB}",
)

# Configure Celery behavior
celery_app.conf.update(
    task_serializer="json",          # Serialize tasks as JSON (human-readable, language-agnostic)
    accept_content=["json"],         # Only accept JSON (rejects pickle for security)
    result_serializer="json",        # Serialize results as JSON
    timezone="UTC",                  # Use UTC for all timestamps
    enable_utc=True,                 # Enable UTC timezone support
    task_track_started=True,         # Track task start time (visible in task status)
    worker_concurrency=4,            # Number of concurrent tasks per worker process
    task_acks_late=True,             # Acknowledge task AFTER completion (prevents loss on crash)
    # Task routing - maps task names to queues
    # The API sends tasks with "app.tasks.*" names, workers must match
    task_routes={
        "app.tasks.heavy_processing": {"queue": "heavy"},
        "app.tasks.batch_process": {"queue": "batch"},
        "app.tasks.*": {"queue": "default"},
    },
)
