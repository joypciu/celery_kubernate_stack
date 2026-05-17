"""Test configuration for the API test suite.

This module sets up isolated test fixtures so that tests don't
depend on external services like Redis or a real database.
"""
import os
import tempfile
import pytest
import pytest_asyncio
from unittest.mock import patch, MagicMock, AsyncMock
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import text
from app.database import Base
from app.main import app


# Use a temp file for the test database
TEST_DB_FILE = os.path.join(tempfile.gettempdir(), "test_api.db")
TEST_DB_URL = f"sqlite+aiosqlite:///{TEST_DB_FILE}"

test_engine = create_async_engine(TEST_DB_URL, echo=False)
test_session_factory = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)


@pytest.fixture(autouse=True)
def mock_external_services():
    """Mock all external services (Redis, Celery) so tests don't need them."""
    # Mock Redis client
    redis_mock = MagicMock()
    redis_mock.get.return_value = None
    redis_mock.setex.return_value = None
    redis_mock.delete.return_value = None
    redis_mock.scan_iter.return_value = []
    redis_mock.ping.return_value = True

    # Mock Celery send_task (prevents connection attempts)
    celery_send_task_mock = MagicMock(return_value=MagicMock(id="test-task-id"))

    with patch("app.storage.redis_client", redis_mock), \
         patch("app.routers.v1.celery_app.send_task", celery_send_task_mock), \
         patch("app.routers.v2.celery_app.send_task", celery_send_task_mock):
        yield


@pytest.fixture(autouse=True)
def override_db_session():
    """Override the app's database session with the test session."""
    with patch("app.storage.async_session", test_session_factory):
        yield


@pytest_asyncio.fixture(scope="session")
async def setup_test_db():
    """Create test database tables once for all tests."""
    if os.path.exists(TEST_DB_FILE):
        try:
            os.remove(TEST_DB_FILE)
        except PermissionError:
            pass

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await test_engine.dispose()
    if os.path.exists(TEST_DB_FILE):
        try:
            os.remove(TEST_DB_FILE)
        except PermissionError:
            pass


@pytest_asyncio.fixture
async def client(setup_test_db):
    """Create an async HTTP client for testing."""
    # Clear all data before each test
    async with test_engine.begin() as conn:
        await conn.execute(text("DELETE FROM items"))

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
