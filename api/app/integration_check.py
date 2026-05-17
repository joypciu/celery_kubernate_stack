"""Integration checks for system dependencies.

This module verifies that all external services (database, Redis, Celery)
are reachable and working correctly. It runs on application startup
and is also available via the /health/detailed endpoint.

Why this exists:
    Starting the API doesn't mean it can actually work. If Redis is down,
    caching fails. If the database is unreachable, all CRUD operations fail.
    These checks catch problems early so they can be fixed before users notice.

Usage:
    # Run on startup (automatic)
    from app.integration_check import run_integration_checks
    results = await run_integration_checks()

    # Run manually
    python -m app.integration_check
"""
import asyncio
import redis
import logging
from app.database import async_session
from app.models import Item
from sqlalchemy import select
from app.celery_app import celery_app

logger = logging.getLogger(__name__)


async def check_database() -> str:
    """Verify the database is reachable and responsive.

    Executes a minimal query (SELECT 1) to confirm connectivity.
    This doesn't check if tables exist - that's handled by the lifespan.

    Returns:
        "ok" if the database is reachable, or an error message.
    """
    try:
        async with async_session() as session:
            await session.execute(select(1))
        return "ok"
    except Exception as e:
        logger.error(f"Database check failed: {e}")
        return f"failed: {e}"


async def check_redis() -> str:
    """Verify Redis is reachable and responsive.

    Sends a PING command and expects a PONG response.
    Redis is used for both caching and as the Celery message broker.

    Returns:
        "ok" if Redis is reachable, or an error message.
    """
    from app.storage import redis_client
    try:
        pong = redis_client.ping()
        return "ok" if pong else "failed: no response"
    except Exception as e:
        logger.error(f"Redis check failed: {e}")
        return f"failed: {e}"


async def check_celery_broker() -> str:
    """Verify the Celery message broker (Redis) is reachable.

    The broker is where tasks are sent. If it's down, the API can't
    trigger background processing.

    Returns:
        "ok" if the broker is reachable, or an error message.
    """
    try:
        conn = celery_app.connection()
        conn.ensure_connection(max_retries=1)
        conn.release()
        return "ok"
    except Exception as e:
        logger.error(f"Celery broker check failed: {e}")
        return f"failed: {e}"


async def check_celery_backend() -> str:
    """Verify the Celery result backend (Redis) is reachable.

    The backend stores task results. If it's down, the API can't
    check the status of background tasks.

    Returns:
        "ok" if the backend is reachable, or an error message.
    """
    try:
        conn = celery_app.backend.client
        conn.ping()
        return "ok"
    except Exception as e:
        logger.error(f"Celery backend check failed: {e}")
        return f"failed: {e}"


async def run_integration_checks() -> dict:
    """Run all integration checks and return results.

    Returns:
        dict: Check names mapped to their status ("ok" or error message).
              Keys: database, redis, celery_broker, celery_backend
    """
    checks = {
        "database": await check_database(),
        "redis": await check_redis(),
        "celery_broker": await check_celery_broker(),
        "celery_backend": await check_celery_backend(),
    }
    return checks


if __name__ == "__main__":
    """Run integration checks from the command line.

    Useful for debugging connectivity issues without starting the full API.
    Exit code 0 means all checks passed, 1 means at least one failed.
    """
    logging.basicConfig(level=logging.INFO)
    results = asyncio.run(run_integration_checks())
    all_ok = all(v == "ok" for v in results.values())
    for check, status in results.items():
        mark = "PASS" if status == "ok" else "FAIL"
        print(f"[{mark}] {check}: {status}")
    if not all_ok:
        print("\nWARNING: Some integration checks failed. The system may not work correctly.")
        exit(1)
    else:
        print("\nAll integration checks passed.")
        exit(0)
