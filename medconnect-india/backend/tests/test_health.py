import pytest
from httpx import AsyncClient
from app.core.config import settings


@pytest.mark.asyncio
async def test_root_endpoint(client: AsyncClient):
    response = await client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["project"] == settings.PROJECT_NAME
    assert data["status"] == "online"
    assert "version" in data
    assert "health" in data


@pytest.mark.asyncio
async def test_health_check_endpoint(client: AsyncClient):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert "project" in data
    assert data["project"] == settings.PROJECT_NAME
    assert "database_connected" in data
    assert "timestamp" in data
    assert response.headers.get("X-Request-ID") is not None
    assert response.headers.get("X-Response-Time-Ms") is not None
