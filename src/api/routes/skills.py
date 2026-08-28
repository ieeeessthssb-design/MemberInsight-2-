from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.crud import skill_crud
from src.api.schemas.skill import SkillCreate, SkillUpdate, SkillResponse

router = APIRouter()


@router.get("/", response_model=list[SkillResponse])
async def list_skills(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    return await skill_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=SkillResponse, status_code=201)
async def create_skill(
    skill_in: SkillCreate,
    db: AsyncSession = Depends(get_db),
):
    existing = await skill_crud.get_by_name(db, name=skill_in.nom)
    if existing:
        raise HTTPException(status_code=409, detail="Skill already exists")
    return await skill_crud.create(db, obj_in=skill_in)


@router.get("/{skill_id}", response_model=SkillResponse)
async def get_skill(
    skill_id: int,
    db: AsyncSession = Depends(get_db),
):
    skill = await skill_crud.get(db, skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    return skill


@router.put("/{skill_id}", response_model=SkillResponse)
async def update_skill(
    skill_id: int,
    skill_in: SkillUpdate,
    db: AsyncSession = Depends(get_db),
):
    skill = await skill_crud.get(db, skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    return await skill_crud.update(db, db_obj=skill, obj_in=skill_in)


@router.delete("/{skill_id}", status_code=204)
async def delete_skill(
    skill_id: int,
    db: AsyncSession = Depends(get_db),
):
    skill = await skill_crud.remove(db, id=skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
