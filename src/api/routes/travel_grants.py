import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.crud import travel_grant_crud
from src.api.schemas.travel_grant import TravelGrantCreate, TravelGrantUpdate, TravelGrantResponse
from src.api.services.scores import refresh_member_score

router = APIRouter()


@router.get("/", response_model=list[TravelGrantResponse])
async def list_travel_grants(
    skip: int = 0,
    limit: int = 100,
    status: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    if status:
        return await travel_grant_crud.get_by_status(db, status=status, skip=skip, limit=limit)
    return await travel_grant_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/members/{member_id}", response_model=TravelGrantResponse, status_code=201)
async def create_travel_grant(
    member_id: uuid.UUID,
    grant_in: TravelGrantCreate,
    db: AsyncSession = Depends(get_db),
):
    grant = await travel_grant_crud.create(db, member_id=str(member_id), obj_in=grant_in)
    # A Travel Grant application is worth +1 in the barème (any status).
    await refresh_member_score(db, member_id)
    return grant


@router.get("/members/{member_id}", response_model=list[TravelGrantResponse])
async def get_member_grants(
    member_id: uuid.UUID,
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    return await travel_grant_crud.get_by_member(db, member_id=str(member_id), skip=skip, limit=limit)


@router.put("/{grant_id}", response_model=TravelGrantResponse)
async def update_travel_grant(
    grant_id: int,
    grant_in: TravelGrantUpdate,
    db: AsyncSession = Depends(get_db),
):
    grant = await travel_grant_crud.get(db, grant_id)
    if not grant:
        raise HTTPException(status_code=404, detail="Travel grant not found")
    return await travel_grant_crud.update(db, db_obj=grant, obj_in=grant_in)
