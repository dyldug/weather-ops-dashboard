import pytest

from backend.provider import _cache


@pytest.fixture(autouse=True)
def isolate_provider_cache():
    _cache.clear()
    yield
    _cache.clear()
