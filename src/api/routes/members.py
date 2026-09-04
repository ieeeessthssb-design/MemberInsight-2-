import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.crud import member_crud
from src.api.schemas.member import MemberCreate, MemberUpdate, MemberResponse
from src.api.schemas.skill import SkillResponse
from src.api.schemas.certification import CertificationResponse
from src.api.schemas.engagement import EngagementResponse

router = APIRouter()


@router.get("/", response_model=list[MemberResponse])
async def list_members(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = False,
    db: AsyncSession = Depends(get_db),
):
    """List all members with pagination."""
    if active_only:
        members = await member_crud.get_active(db, skip=skip, limit=limit)
    else:
        members = await member_crud.get_multi(db, skip=skip, limit=limit)
    return members


@router.post("/", response_model=MemberResponse, status_code=201)
async def create_member(
    member_in: MemberCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new member."""
    existing = await member_crud.get_by_email(db, email=member_in.email)
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    return await member_crud.create(db, obj_in=member_in)


@router.get("/{member_id}", response_model=MemberResponse)
async def get_member(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a member by ID with relationships."""
    member = await member_crud.get(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@router.put("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: uuid.UUID,
    member_in: MemberUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a member."""
    member = await member_crud.get(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return await member_crud.update(db, db_obj=member, obj_in=member_in)


@router.delete("/{member_id}", status_code=204)
async def delete_member(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a member."""
    member = await member_crud.remove(db, id=member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")


# ── Nested Resources ──

@router.get("/{member_id}/skills", response_model=list[SkillResponse])
async def get_member_skills(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all skills for a member."""
    member = await member_crud.get(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return [ms.skill for ms in member.skills]


@router.get("/{member_id}/certifications", response_model=list[CertificationResponse])
async def get_member_certifications(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all certifications for a member."""
    certs = await member_crud.get_member_certifications(db, member_id)
    return certs


@router.get("/{member_id}/scores", response_model=list[EngagementResponse])
async def get_member_scores(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get engagement scores for a member."""
    scores = await member_crud.get_member_scores(db, member_id)
    return scores
