import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.crud import engagement_crud
from src.api.schemas.engagement import (
    EngagementCreate,
    EngagementUpdate,
    EngagementResponse,
)
from src.api.services.scores import recompute_scores

router = APIRouter()


@router.get("/", response_model=list[EngagementResponse])
async def list_scores(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    return await engagement_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/members/{member_id}", response_model=EngagementResponse, status_code=201)
async def create_score(
    member_id: uuid.UUID,
    score_in: EngagementCreate,
    db: AsyncSession = Depends(get_db),
):
    return await engagement_crud.create(db, member_id=str(member_id), obj_in=score_in)


@router.get("/members/{member_id}", response_model=EngagementResponse)
async def get_member_score(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    score = await engagement_crud.get_by_member(db, member_id=str(member_id))
    if not score:
        raise HTTPException(status_code=404, detail="No engagement score found")
    return score


@router.put("/members/{member_id}", response_model=EngagementResponse)
async def update_score(
    member_id: uuid.UUID,
    score_in: EngagementUpdate,
    db: AsyncSession = Depends(get_db),
):
    score = await engagement_crud.get_by_member(db, member_id=str(member_id))
    if not score:
        raise HTTPException(status_code=404, detail="No engagement score found")
    return await engagement_crud.update(db, db_obj=score, obj_in=score_in)


@router.post("/recalculate")
async def recalculate_all_scores(db: AsyncSession = Depends(get_db)):
    """Recompute the engagement score of every member from the raw data."""
    count = await recompute_scores(db)
    return {"recalculated": count}


@router.post("/recalculate/{member_id}")
async def recalculate_member_score(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Recompute the engagement score of a single member."""
    try:
        count = await recompute_scores(db, member_id=str(member_id))
    except ValueError:
        raise HTTPException(status_code=404, detail="Member not found")
    return {"recalculated": count}
