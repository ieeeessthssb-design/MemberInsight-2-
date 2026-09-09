from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.crud import event_crud
from src.api.schemas.event import EventCreate, EventUpdate, EventResponse
from src.api.schemas.participation import ParticipationResponse
from src.api.services.images import shrink_data_uri

router = APIRouter()


@router.get("/", response_model=list[EventResponse])
async def list_events(
    skip: int = 0,
    limit: int = 100,
    event_type: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    if event_type:
        return await event_crud.get_by_type(db, event_type=event_type, skip=skip, limit=limit)
    return await event_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=EventResponse, status_code=201)
async def create_event(
    event_in: EventCreate,
    db: AsyncSession = Depends(get_db),
):
    payload = event_in.model_dump()
    # Multi-MB banners made the events list response ~1.9 MB and the route
    # 3-15x slower than every other endpoint — normalize before storing.
    payload["banner"] = shrink_data_uri(payload.get("banner"))
    return await event_crud.create(db, obj_in=EventCreate(**payload))


@router.get("/by-slug/{slug}", response_model=EventResponse)
async def get_event_by_slug(
    slug: str,
    db: AsyncSession = Depends(get_db),
):
    """Get an event by URL slug (addressable deep links)."""
    event = await event_crud.get_by_slug(db, slug)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.get("/{event_id}", response_model=EventResponse)
async def get_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
):
    event = await event_crud.get(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return event


@router.put("/{event_id}", response_model=EventResponse)
async def update_event(
    event_id: int,
    event_in: EventUpdate,
    db: AsyncSession = Depends(get_db),
):
    event = await event_crud.get(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    payload = event_in.model_dump(exclude_unset=True)
    if "banner" in payload:
        payload["banner"] = shrink_data_uri(payload["banner"])
    return await event_crud.update(
        db, db_obj=event, obj_in=EventUpdate(**payload)
    )


@router.delete("/{event_id}", status_code=204)
async def delete_event(
    event_id: int,
    db: AsyncSession = Depends(get_db),
):
    event = await event_crud.remove(db, id=event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")


@router.get("/{event_id}/participants", response_model=list[ParticipationResponse])
async def get_event_participants(
    event_id: int,
    db: AsyncSession = Depends(get_db),
):
    event = await event_crud.get(db, event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    return await event_crud.get_participants(db, event_id)
