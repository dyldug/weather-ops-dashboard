import httpx
from fastapi.testclient import TestClient

from backend.main import app


def test_incomplete_provider_payload_is_502(monkeypatch):
    async def fake_get(self, url, **kwargs):
        body = (
            {"results": [{"name": "Test", "latitude": 1, "longitude": 2}]}
            if "geocoding" in url
            else {"current": {"time": "now"}, "daily": {"time": []}}
        )
        return httpx.Response(200, request=httpx.Request("GET", url), json=body)

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    with TestClient(app) as client:
        response = client.get("/api/weather?city=Test")
    assert response.status_code == 502


def test_incomplete_geocoding_payload_is_502(monkeypatch):
    async def fake_get(self, url, **kwargs):
        return httpx.Response(
            200,
            request=httpx.Request("GET", url),
            json={"results": [{"name": "Broken"}]},
        )

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    with TestClient(app) as client:
        assert client.get("/api/weather?city=Test").status_code == 502
