import logging
from typing import Any

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.locations import resolve_saved_location
from backend.locations import router as locations_router
from backend.models import SearchHistory
from backend.provider import provider_json

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Weather Ops API",
    version="0.2.0",
)

instrumentator = Instrumentator(excluded_handlers=["/health", "/metrics"])

instrumentator.instrument(app)
instrumentator.expose(app)

app.include_router(locations_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)


GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


@app.get("/health")
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/weather")
async def get_weather(
    city: str = Query(min_length=1, max_length=100),
    saved_location: dict[str, Any] | None = Depends(resolve_saved_location),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    async with httpx.AsyncClient(timeout=httpx.Timeout(6.0, connect=3.0)) as client:
        try:
            if saved_location is not None:
                location = saved_location
            else:
                geocoding_data, geocoding_stale = await provider_json(
                    client,
                    GEOCODING_URL,
                    params={
                        "name": city,
                        "count": 1,
                        "language": "en",
                        "format": "json",
                    },
                )
                locations = geocoding_data.get("results", [])

                if not locations:
                    raise HTTPException(
                        status_code=404,
                        detail=f"No location found for '{city}'.",
                    )

                if (
                    not isinstance(locations, list)
                    or not isinstance(locations[0], dict)
                    or not all(
                        key in locations[0] for key in ("name", "latitude", "longitude")
                    )
                ):
                    raise HTTPException(
                        status_code=502,
                        detail="Weather provider returned incomplete location data.",
                    )
                location = locations[0]

            forecast_data, forecast_stale = await provider_json(
                client,
                FORECAST_URL,
                params={
                    "latitude": location["latitude"],
                    "longitude": location["longitude"],
                    "current": (
                        "temperature_2m,"
                        "relative_humidity_2m,"
                        "weather_code,"
                        "wind_speed_10m"
                    ),
                    "daily": "temperature_2m_max,temperature_2m_min",
                    "forecast_days": 1,
                    "timezone": "auto",
                },
            )

        except httpx.HTTPError as error:
            raise HTTPException(
                status_code=502,
                detail="Weather provider is unavailable.",
            ) from error

    current = forecast_data.get("current")
    daily = forecast_data.get("daily")

    if not current or not daily:
        raise HTTPException(
            status_code=502,
            detail="Weather provider returned no current weather.",
        )

    try:
        result = {
            "location": {
                "name": location["name"],
                "country": location.get("country"),
                "latitude": location["latitude"],
                "longitude": location["longitude"],
                "timezone": forecast_data.get("timezone"),
            },
            "current": {
                "local_time": current["time"],
                "temperature_c": current["temperature_2m"],
                "humidity_percent": current["relative_humidity_2m"],
                "wind_speed_kmh": current["wind_speed_10m"],
                "weather_code": current["weather_code"],
            },
            "today": {
                "date": daily["time"][0],
                "temperature_high_c": daily["temperature_2m_max"][0],
                "temperature_low_c": daily["temperature_2m_min"][0],
            },
        }
    except (KeyError, IndexError, TypeError) as error:
        raise HTTPException(
            status_code=502, detail="Weather provider returned incomplete data."
        ) from error

    history = SearchHistory(
        name=location["name"],
        country=location.get("country"),
        latitude=location["latitude"],
        longitude=location["longitude"],
    )
    history_recorded = True
    try:
        db.add(history)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        history_recorded = False
        logger.warning("search_history_write_failed")

    result["status"] = {
        "stale": forecast_stale or (saved_location is None and geocoding_stale),
        "history_recorded": history_recorded,
    }

    return result
