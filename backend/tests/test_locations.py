"""PostgreSQL integration tests; enable with RUN_DB_TESTS=1 after migrations."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.database import engine, get_db
from backend.main import app
from backend.models import SearchHistory

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_DB_TESTS") != "1",
    reason="Set RUN_DB_TESTS=1 with a migrated PostgreSQL database",
)


@pytest.fixture
def db_session():
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            try:
                yield session
            finally:
                transaction.rollback()


@pytest.fixture
def client(db_session):
    def override_db():
        yield db_session

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)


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


@pytest.mark.parametrize(
    "changes",
    [
        {"name": "   "},
        {"latitude": 91},
        {"longitude": -181},
    ],
)
def test_invalid_location(client, changes):
    payload = {"name": "City", "latitude": 10, "longitude": 20, **changes}
    assert client.post("/api/locations", json=payload).status_code == 422


def test_saved_coordinates_skip_geocoding(client, monkeypatch, db_session):
    import httpx

    response = client.post(
        "/api/locations",
        json={
            "name": "Test City",
            "latitude": -88.123456789,
            "longitude": -178.987654321,
        },
    )
    assert response.status_code == 201
    saved = response.json()
    calls = []

    async def fake_get(self, url, **kwargs):
        calls.append((url, kwargs["params"]))
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={
                "timezone": "UTC",
                "current": {
                    "time": "2026-12-03T12:00",
                    "temperature_2m": 20,
                    "relative_humidity_2m": 50,
                    "weather_code": 0,
                    "wind_speed_10m": 5,
                },
                "daily": {
                    "time": ["2026-12-03"],
                    "temperature_2m_max": [22],
                    "temperature_2m_min": [15],
                },
            },
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)

    response = client.get(
        "/api/weather",
        params={
            "city": "Test City",
            "location_id": saved["id"],
        },
    )
    assert response.status_code == 200
    assert len(calls) == 1
    assert calls[0][1]["latitude"] == saved["latitude"]
    assert calls[0][1]["longitude"] == saved["longitude"]
    assert response.json()["location"]["name"] == "Test City"

    first = db_session.scalars(
        select(SearchHistory).order_by(SearchHistory.id.desc()).limit(1)
    ).one()
    assert first.name == saved["name"]
    assert first.latitude == saved["latitude"]
    assert first.longitude == saved["longitude"]
    assert first.searched_at is not None

    response = client.get(
        "/api/weather",
        params={
            "city": "Test City",
            "location_id": saved["id"],
        },
    )
    assert response.status_code == 200

    second = db_session.scalars(
        select(SearchHistory).order_by(SearchHistory.id.desc()).limit(1)
    ).one()
    assert second.id != first.id

    assert client.delete(f"/api/locations/{saved['id']}").status_code == 204

    db_session.expire_all()
    assert db_session.get(SearchHistory, first.id) is not None
    assert db_session.get(SearchHistory, second.id) is not None


def test_cors_allows_writes(client):
    for method in ["POST", "DELETE"]:
        response = client.options(
            "/api/locations",
            headers={
                "Origin": "http://localhost:5173",
                "Access-Control-Request-Method": method,
                "Access-Control-Request-Headers": "content-type",
            },
        )
        assert response.status_code == 200


@pytest.mark.parametrize(
    "provider_status, provider_body, expected_status",
    [
        (200, {"results": []}, 404),
        (503, {}, 502),
    ],
)
def test_failed_lookup_does_not_record_history(
    client,
    monkeypatch,
    db_session,
    provider_status,
    provider_body,
    expected_status,
):
    import httpx

    before = list(
        db_session.scalars(select(SearchHistory.id).order_by(SearchHistory.id))
    )

    async def fake_get(self, url, **kwargs):
        return httpx.Response(
            provider_status,
            request=httpx.Request("GET", url),
            json=provider_body,
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)

    response = client.get(
        "/api/weather",
        params={"city": "Unknown Test City"},
    )
    assert response.status_code == expected_status

    after = list(
        db_session.scalars(select(SearchHistory.id).order_by(SearchHistory.id))
    )
    assert after == before


def test_history_failure_does_not_hide_weather(client, monkeypatch):
    import httpx
    from sqlalchemy.exc import SQLAlchemyError

    async def fake_get(self, url, **kwargs):
        body = (
            {"results": [{"name": "Test", "latitude": 1, "longitude": 2}]}
            if "geocoding" in url
            else {
                "timezone": "UTC",
                "current": {
                    "time": "2026-12-14T12:00",
                    "temperature_2m": 20,
                    "relative_humidity_2m": 50,
                    "weather_code": 0,
                    "wind_speed_10m": 5,
                },
                "daily": {
                    "time": ["2026-12-14"],
                    "temperature_2m_max": [22],
                    "temperature_2m_min": [15],
                },
            }
        )
        return httpx.Response(200, request=httpx.Request("GET", url), json=body)

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    monkeypatch.setattr(
        Session, "commit", lambda self: (_ for _ in ()).throw(SQLAlchemyError())
    )
    response = client.get("/api/weather?city=Test")
    assert response.status_code == 200
    assert response.json()["status"]["history_recorded"] is False


def test_forecast_includes_hourly_and_daily_fields(client, monkeypatch):
    import httpx

    async def fake_get(self, url, **kwargs):
        if "geocoding" in url:
            body = {
                "results": [{"name": "Ashdod", "latitude": 31.8, "longitude": 34.6}]
            }
        else:
            assert kwargs["params"]["forecast_days"] == 7
            assert "uv_index" in kwargs["params"]["hourly"]
            body = {
                "timezone": "Asia/Jerusalem",
                "current": {
                    "time": "2026-12-14T12:00",
                    "temperature_2m": 20,
                    "relative_humidity_2m": 50,
                    "wind_speed_10m": 5,
                    "weather_code": 2,
                    "apparent_temperature": 19,
                    "cloud_cover": 35,
                    "is_day": 1,
                },
                "hourly": {
                    "time": ["2026-12-14T13:00"],
                    "temperature_2m": [21],
                    "weather_code": [2],
                    "uv_index": [3],
                    "cloud_cover": [40],
                    "precipitation_probability": [20],
                },
                "daily": {
                    "time": ["2026-12-14"],
                    "temperature_2m_max": [22],
                    "temperature_2m_min": [15],
                    "sunrise": ["2026-12-14T06:30"],
                    "sunset": ["2026-12-14T16:40"],
                    "uv_index_max": [4],
                },
            }
        return httpx.Response(200, request=httpx.Request("GET", url), json=body)

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    response = client.get("/api/weather?city=Ashdod")
    assert response.status_code == 200
    data = response.json()
    assert data["location"]["timezone"] == "Asia/Jerusalem"
    assert data["current"]["feels_like_c"] == 19
    assert data["hourly"][0]["uv_index"] == 3
    assert data["hourly"][0]["rain_probability"] == 20
    assert data["days"][0]["sunrise"].endswith("06:30")
    assert data["days"][0]["uv_max"] == 4
