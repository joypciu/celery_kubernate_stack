import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    response = await client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"
    assert "v1" in data["versions"]
    assert "v2" in data["versions"]


@pytest.mark.asyncio
async def test_detailed_health_check(client: AsyncClient):
    response = await client.get("/health/detailed")
    assert response.status_code == 200
    data = response.json()
    assert "checks" in data
    assert "database" in data["checks"]
    assert "redis" in data["checks"]


@pytest.mark.asyncio
async def test_create_item_v1(client: AsyncClient):
    response = await client.post(
        "/api/v1/items",
        json={"name": "Test Item", "description": "A test item"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Item"
    assert data["description"] == "A test item"
    assert "id" in data
    assert "created_at" in data


@pytest.mark.asyncio
async def test_create_item_v2(client: AsyncClient):
    response = await client.post(
        "/api/v2/items",
        json={"name": "Priority Item", "description": "High priority", "category": "urgent", "priority": 5},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Priority Item"
    assert data["category"] == "urgent"
    assert data["priority"] == 5


@pytest.mark.asyncio
async def test_list_items_v1(client: AsyncClient):
    await client.post("/api/v1/items", json={"name": "Item 1"})
    await client.post("/api/v1/items", json={"name": "Item 2"})
    response = await client.get("/api/v1/items")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2


@pytest.mark.asyncio
async def test_list_items_v2_with_filter(client: AsyncClient):
    await client.post("/api/v2/items", json={"name": "A", "category": "test", "priority": 1})
    await client.post("/api/v2/items", json={"name": "B", "category": "other", "priority": 2})
    response = await client.get("/api/v2/items?category=test")
    assert response.status_code == 200
    data = response.json()
    assert all(item["category"] == "test" for item in data)


@pytest.mark.asyncio
async def test_pagination(client: AsyncClient):
    for i in range(10):
        await client.post("/api/v1/items", json={"name": f"Item {i}"})
    response = await client.get("/api/v1/items?limit=5&skip=0")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 5


@pytest.mark.asyncio
async def test_get_item(client: AsyncClient):
    create_response = await client.post("/api/v1/items", json={"name": "Get Me"})
    item_id = create_response.json()["id"]
    response = await client.get(f"/api/v1/items/{item_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "Get Me"


@pytest.mark.asyncio
async def test_get_item_not_found(client: AsyncClient):
    response = await client.get("/api/v1/items/nonexistent")
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_item(client: AsyncClient):
    create_response = await client.post("/api/v1/items", json={"name": "Update Me"})
    item_id = create_response.json()["id"]
    response = await client.put(
        f"/api/v1/items/{item_id}",
        json={"name": "Updated Name"},
    )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated Name"


@pytest.mark.asyncio
async def test_delete_item(client: AsyncClient):
    create_response = await client.post("/api/v1/items", json={"name": "Delete Me"})
    item_id = create_response.json()["id"]
    response = await client.delete(f"/api/v1/items/{item_id}")
    assert response.status_code == 204
    get_response = await client.get(f"/api/v1/items/{item_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_batch_create_v2(client: AsyncClient):
    response = await client.post(
        "/api/v2/items/batch",
        json=[
            {"name": "Batch 1", "category": "test", "priority": 1},
            {"name": "Batch 2", "category": "test", "priority": 2},
        ],
    )
    assert response.status_code == 201
    data = response.json()
    assert len(data) == 2


@pytest.mark.asyncio
async def test_request_id_header(client: AsyncClient):
    response = await client.get("/health")
    assert "x-request-id" in response.headers
