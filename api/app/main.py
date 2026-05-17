"""FastAPI application entry point.

This module creates and configures the FastAPI application. It sets up:
- Database initialization (creates tables on startup)
- Integration checks (verifies DB, Redis, and Celery connectivity)
- CORS middleware (controls which domains can access the API)
- Request ID middleware (adds unique ID to every request for tracing)
- Global error handler (catches all unhandled exceptions)
- Structured JSON logging (machine-parseable log output)
- Health check endpoints
- Versioned API routers (v1 and v2)

Environment variables:
    LOG_LEVEL: Logging level (debug, info, warning, error) - default: info
    CORS_ORIGINS: Comma-separated list of allowed origins, or "*" for all - default: *
"""
import os
import uuid
import logging
import json
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from app.database import engine, Base
from app.routers import v1, v2


class JSONFormatter(logging.Formatter):
    """Format log entries as JSON for machine parsing.

    Standard log formats are hard to parse programmatically. JSON logs
    can be easily ingested by log aggregation systems (ELK, Loki, etc.).

    Example output:
        {
            "timestamp": "2024-01-15T10:30:00+00:00",
            "level": "INFO",
            "logger": "app.main",
            "message": "Server started",
            "module": "main",
            "function": "lifespan",
            "line": 50,
            "request_id": "abc-123"
        }
    """
    def format(self, record):
        log_entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
        }
        if record.exc_info and record.exc_info[0]:
            log_entry["exception"] = self.formatException(record.exc_info)
        if hasattr(record, "request_id"):
            log_entry["request_id"] = record.request_id
        return json.dumps(log_entry)


def setup_logging():
    """Configure application-wide JSON logging.

    Replaces the default text log formatter with JSONFormatter.
    Log level is controlled by the LOG_LEVEL environment variable.
    """
    log_level = os.getenv("LOG_LEVEL", "info").upper()
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    root_logger = logging.getLogger()
    root_logger.setLevel(getattr(logging, log_level, logging.INFO))
    root_logger.addHandler(handler)
    # Remove any non-JSON handlers to prevent duplicate logs
    for handler in root_logger.handlers[:]:
        if isinstance(handler, logging.StreamHandler) and not isinstance(handler.formatter, JSONFormatter):
            root_logger.removeHandler(handler)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle manager.

    Runs on startup and shutdown. On startup:
    1. Creates database tables if they don't exist
    2. Runs integration checks (DB, Redis, Celery connectivity)

    This replaces the old @app.on_event("startup") decorator pattern.
    """
    logger = logging.getLogger(__name__)
    logger.info("Creating database tables...")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Database tables created.")

    logger.info("Running integration checks...")
    from app.integration_check import run_integration_checks
    results = await run_integration_checks()
    for check, status in results.items():
        logger.info(f"  {check}: {status}")
    logger.info("Integration checks complete.")

    yield
    # Code here would run on shutdown (cleanup, etc.)


setup_logging()

app = FastAPI(
    title="Items API",
    version="1.0.0",
    description="CRUD API with versioned routes, Celery background tasks, Redis caching, and SQLite/PostgreSQL database",
    lifespan=lifespan,
)

# Configure CORS - controls which web domains can make requests to this API
# In production, replace "*" with specific domains for security
cors_origins = os.getenv("CORS_ORIGINS", "*")
if cors_origins == "*":
    allow_origins = ["*"]
else:
    allow_origins = [o.strip() for o in cors_origins.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_id(request: Request, call_next):
    """Add a unique request ID to every request and response.

    The ID is used for tracing requests through logs. If the client
    provides an X-Request-ID header, that's used; otherwise a UUID is generated.

    This is essential for debugging in production - you can trace a single
    request across all log entries by filtering on the request ID.
    """
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Catch all unhandled exceptions and return a consistent error response.

    Without this, FastAPI returns raw Python tracebacks which:
    1. Expose internal implementation details (security risk)
    2. Are inconsistent in format
    3. Don't include the request ID for debugging

    This handler logs the full error server-side but returns a clean
    JSON response to the client.
    """
    request_id = request.headers.get("X-Request-ID", "unknown")
    logger = logging.getLogger(__name__)
    logger.error(f"Unhandled exception: {exc}", exc_info=True, extra={"request_id": request_id})
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": "An unexpected error occurred",
            "request_id": request_id,
        },
    )


# Register versioned API routers
app.include_router(v1.router)
app.include_router(v2.router)


@app.get("/health")
async def health_check():
    """Basic health check endpoint.

    Returns quickly without checking dependencies.
    Used by load balancers and orchestrators for liveness checks.
    """
    return {"status": "healthy", "versions": ["v1", "v2"]}


@app.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check that verifies all dependencies.

    Checks database connectivity, Redis connectivity, and Celery worker status.
    Used for readiness checks and manual diagnostics.
    """
    from app.integration_check import run_integration_checks
    results = await run_integration_checks()
    all_healthy = all(v == "ok" for v in results.values())
    return {
        "status": "healthy" if all_healthy else "degraded",
        "checks": results,
        "versions": ["v1", "v2"],
    }
