"""PostgreSQL integration tests; enable with RUN_DB_TESTS=1 after migrations."""
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.database import engine, get_db
from backend.main import app

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_DB_TESTS") != "1",
    reason="Set RUN_DB_TESTS=1 with a migrated PostgreSQL database",
)


@pytest.fixture
def client():
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            def override_db():
                yield session

            app.dependency_overrides[get_db] = override_db
            try:
                with TestClient(app) as test_client:
                    yield test_client
            finally:
                app.dependency_overrides.pop(get_db, None)
                transaction.rollback()


def test_saved_location_lifecycle(client):
    before = client.get("/api/locations").json()
    payload = {
        "name": "  Integration Test City  ",
        "country": None,
        "latitude": -89.123456789,
        "longitude": -179.987654321,
    }
    response = client.post("/api/locations", json=payload)
    assert response.status_code == 201
    saved = response.json()
    assert saved["name"] == "Integration Test City"
    assert saved["created_at"]
    duplicate = client.post("/api/locations", json=payload)
    assert duplicate.status_code == 409
    rows = client.get("/api/locations").json()
    assert len(rows) == len(before) + 1
    assert any(row["id"] == saved["id"] for row in rows)
    response = client.delete(f"/api/locations/{saved['id']}")
    assert response.status_code == 204
    assert response.content == b""
    assert client.delete(f"/api/locations/{saved['id']}").status_code == 404
    assert client.get("/api/locations").json() == before


@pytest.mark.parametrize("changes", [
    {"name": "   "}, {"latitude": 91}, {"longitude": -181},
])
def test_invalid_location(client, changes):
    payload = {"name": "City", "latitude": 10, "longitude": 20, **changes}
    assert client.post("/api/locations", json=payload).status_code == 422


def test_saved_coordinates_skip_geocoding(client, monkeypatch):
    import httpx

    response = client.post("/api/locations", json={
        "name": "Test City", "latitude": -88.123456789,
        "longitude": -178.987654321,
    })
    assert response.status_code == 201
    saved = response.json()
    calls = []

    async def fake_get(self, url, **kwargs):
        calls.append((url, kwargs["params"]))
        return httpx.Response(200, request=httpx.Request("GET", url), json={
            "timezone": "UTC",
            "current": {"time": "2026-12-03T12:00", "temperature_2m": 20,
                        "relative_humidity_2m": 50, "weather_code": 0,
                        "wind_speed_10m": 5},
            "daily": {"time": ["2026-12-03"], "temperature_2m_max": [22],
                      "temperature_2m_min": [15]},
        })

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    response = client.get("/api/weather", params={
        "city": "Test City", "location_id": saved["id"],
    })
    assert response.status_code == 200
    assert len(calls) == 1
    assert calls[0][1]["latitude"] == saved["latitude"]
    assert calls[0][1]["longitude"] == saved["longitude"]
    assert response.json()["location"]["name"] == "Test City"


def test_cors_allows_writes(client):
    for method in ["POST", "DELETE"]:
        response = client.options("/api/locations", headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": method,
            "Access-Control-Request-Headers": "content-type",
        })
        assert response.status_code == 200
