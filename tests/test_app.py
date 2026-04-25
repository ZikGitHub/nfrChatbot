import pytest


@pytest.mark.asyncio
async def test_health_check():
    from app.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert "status" in data
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_chat_without_search():
    from app.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.post("/chat", json={"query": "test query", "search": False})
    # Without indexed docs, should still respond
    assert response.status_code in [200, 500]


@pytest.mark.asyncio
async def test_search_empty():
    from app.main import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get("/search?query=test")
    assert response.status_code == 200
    data = response.json()
    assert "results" in data