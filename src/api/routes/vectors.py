from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud import engagement_vector_crud
from src.api.dependencies import get_db, require_officer
from src.api.models.officer import Officer
from src.api.schemas.engagement_vector import EngagementVectorResponse, SegmentCount
from src.api.services.vector_cache import recompute_vector_cache

router = APIRouter()


@router.get("/segments", response_model=list[SegmentCount])
async def get_segment_counts(db: AsyncSession = Depends(get_db)):
    """Member counts per engagement segment (dashboard chart)."""
    return await engagement_vector_crud.segment_counts(db)


@router.get("/", response_model=list[EngagementVectorResponse])
async def list_vectors(db: AsyncSession = Depends(get_db)):
    """Latest v2 vector row for every member."""
    return await engagement_vector_crud.get_latest_all(db)


@router.get("/{member_id}", response_model=EngagementVectorResponse)
async def get_member_vectors(member_id: UUID, db: AsyncSession = Depends(get_db)):
    row = await engagement_vector_crud.get_latest_for_member(db, member_id)
    if not row:
        raise HTTPException(status_code=404, detail="No engagement vectors for this member")
    return row


@router.post("/recompute", status_code=202)
async def recompute_vectors(db: AsyncSession = Depends(get_db), officer: Officer = Depends(require_officer)):
    """Recompute the v2 analytics cache from raw data (officer trigger).

    Delegates to the shared service so the endpoint, ``init_db`` and the
    offline pipeline all apply the identical computation — including
    certifications and skills for ``v_learning``.
    """
    updated = await recompute_vector_cache(db)
    return {"updated": updated}
