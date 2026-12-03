from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import SavedLocation

router = APIRouter(prefix="/api/locations", tags=["locations"])
Database = Annotated[Session, Depends(get_db)]


class LocationCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=200)
    country: str | None = Field(default=None, max_length=200)
    latitude: float = Field(ge=-90, le=90, allow_inf_nan=False)
    longitude: float = Field(ge=-180, le=180, allow_inf_nan=False)


class LocationRead(LocationCreate):
    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
    )

    id: int
    created_at: datetime


@router.get("", response_model=list[LocationRead])
def list_locations(db: Database):
    return db.scalars(
        select(SavedLocation).order_by(SavedLocation.id)
    ).all()


@router.post("", response_model=LocationRead, status_code=201)
def create_location(location: LocationCreate, db: Database):
    saved = SavedLocation(**location.model_dump())
    db.add(saved)

    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        if getattr(error.orig, "sqlstate", None) == "23505":
            raise HTTPException(
                status_code=409,
                detail="Location is already saved.",
            ) from error
        raise

    db.refresh(saved)
    return saved


@router.delete("/{location_id}", status_code=204)
def delete_location(location_id: int, db: Database):
    saved = db.get(SavedLocation, location_id)

    if saved is None:
        raise HTTPException(
            status_code=404,
            detail="Saved location not found.",
        )

    db.delete(saved)
    db.commit()
    return Response(status_code=204)


def resolve_saved_location(db: Database, location_id: int | None = None):
    if location_id is None:
        return None
    saved = db.get(SavedLocation, location_id)
    if saved is None:
        raise HTTPException(status_code=404, detail="Saved location not found.")
    return {
        "name": saved.name,
        "country": saved.country,
        "latitude": saved.latitude,
        "longitude": saved.longitude,
    }
