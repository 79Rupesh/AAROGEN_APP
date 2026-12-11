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


@pytest.mark.asyncio
async def test_health_check_marks_unavailable_database_unready(client: AsyncClient, monkeypatch):
    from app.api.v1 import health

    async def disconnected():
        return False

    monkeypatch.setattr(health, "check_db_health", disconnected)
    response = await client.get("/api/v1/health")
    assert response.status_code == 503
    assert response.json()["database_connected"] is False
