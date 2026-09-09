import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.crud import participation_crud
from src.api.schemas.participation import ParticipationCreate, ParticipationUpdate, ParticipationResponse
from src.api.services.scores import refresh_member_score

router = APIRouter()


@router.get("/", response_model=list[ParticipationResponse])
async def list_participations(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    return await participation_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/members/{member_id}", response_model=ParticipationResponse, status_code=201)
async def create_participation(
    member_id: uuid.UUID,
    part_in: ParticipationCreate,
    db: AsyncSession = Depends(get_db),
):
    part = await participation_crud.create(db, member_id=str(member_id), obj_in=part_in)
    # Enrolling in an event changes the member's engagement score.
    await refresh_member_score(db, member_id)
    return part


@router.get("/members/{member_id}", response_model=list[ParticipationResponse])
async def get_member_participations(
    member_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    return await participation_crud.get_by_member(db, member_id=str(member_id), skip=skip, limit=limit)


@router.delete("/members/{member_id}/events/{event_id}", status_code=204)
async def delete_participation(
    member_id: uuid.UUID,
    event_id: int,
    db: AsyncSession = Depends(get_db),
):
    removed = await participation_crud.remove(db, member_id=str(member_id), event_id=event_id)
    if not removed:
        raise HTTPException(status_code=404, detail="Participation not found")
    await refresh_member_score(db, member_id)
