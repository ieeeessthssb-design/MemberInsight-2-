"""Officer-accessible reference data.

The predefined specialty list is needed by every officer when creating or
editing a member (dropdown options), so it cannot live behind the super-admin
router. Mutation (create/delete) stays super-admin-only on
``/api/v1/admin/specialties``; this read-only mirror is open to any
authenticated officer.
"""
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, require_officer
from src.api.models import Officer, Specialty
from src.api.schemas.registration import SpecialtyResponse

router = APIRouter()


@router.get("/specialties", response_model=list[SpecialtyResponse])
async def list_specialties(
    db: AsyncSession = Depends(get_db),
    current: Officer = Depends(require_officer),
):
    """Predefined specialties, for the member create/edit dropdowns."""
    return list((await db.execute(select(Specialty).order_by(Specialty.nom))).scalars().all())