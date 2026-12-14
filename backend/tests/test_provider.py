import httpx
import pytest
from fastapi import HTTPException

from backend import provider


@pytest.fixture(autouse=True)
def empty_cache():
    provider._cache.clear()
    yield
    provider._cache.clear()


def test_transient_failure_retried():
    import asyncio

    calls = []

    async def run():
        async def handler(request):
            calls.append(request)
            return httpx.Response(503 if len(calls) == 1 else 200, json={"ok": True})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            data, stale = await provider.provider_json(
                client, "https://example.test", {}
            )
            assert data == {"ok": True}
            assert stale is False

    asyncio.run(run())
    assert len(calls) == 2


def test_recent_cache_used_during_outage(monkeypatch):
    import asyncio

    async def run():
        async def handler(request):
            return httpx.Response(503)

        provider._cache[("https://example.test", ())] = (
            provider.time.monotonic() - 90,
            {"ok": True},
        )
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            assert await provider.provider_json(client, "https://example.test", {}) == (
                {"ok": True},
                True,
            )

    asyncio.run(run())


def test_invalid_json_is_controlled_error():
    import asyncio

    async def run():
        async with httpx.AsyncClient(
            transport=httpx.MockTransport(
                lambda request: httpx.Response(200, text="bad")
            )
        ) as client:
            with pytest.raises(HTTPException) as error:
                await provider.provider_json(client, "https://example.test", {})
            assert error.value.status_code == 502

    asyncio.run(run())
