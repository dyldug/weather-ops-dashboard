"""Bounded provider retries and per-process fallback, without caching DB writes."""

import asyncio
import logging
import time
from collections import OrderedDict

import httpx
from fastapi import HTTPException

logger = logging.getLogger(__name__)
_cache: OrderedDict[tuple, tuple[float, dict]] = OrderedDict()
FRESH_SECONDS = 60
STALE_SECONDS = 900
MAX_ENTRIES = 256


async def provider_json(client: httpx.AsyncClient, url: str, params: dict):
    key = (url, tuple(sorted(params.items())))
    cached = _cache.get(key)
    if cached and time.monotonic() - cached[0] < FRESH_SECONDS:
        return cached[1], False
    for attempt in range(2):
        try:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("Expected an object")
            _cache[key] = (time.monotonic(), payload)
            _cache.move_to_end(key)
            while len(_cache) > MAX_ENTRIES:
                _cache.popitem(last=False)
            return payload, False
        except (httpx.HTTPError, ValueError) as error:
            status = getattr(getattr(error, "response", None), "status_code", None)
            logger.warning(
                "weather_provider_failure provider=%s attempt=%s error=%s status=%s",
                "geocoding" if "geocoding" in url else "forecast",
                attempt + 1,
                type(error).__name__,
                status,
            )
            retryable = isinstance(error, httpx.TransportError) or status in (
                429,
                500,
                502,
                503,
                504,
            )
            if attempt == 0 and retryable:
                await asyncio.sleep(0.25)
                continue
            if cached and time.monotonic() - cached[0] < STALE_SECONDS:
                return cached[1], True
            raise HTTPException(
                status_code=502,
                detail="Weather provider is temporarily unavailable. Please try again.",
            ) from error
