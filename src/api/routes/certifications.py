from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.crud import certification_crud
from src.api.schemas.certification import CertificationCreate, CertificationUpdate, CertificationResponse
from src.api.services.scores import refresh_member_score

router = APIRouter()


@router.get("/", response_model=list[CertificationResponse])
async def list_certifications(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    return await certification_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/", response_model=CertificationResponse, status_code=201)
async def create_certification(
    cert_in: CertificationCreate,
    db: AsyncSession = Depends(get_db),
):
    cert = await certification_crud.create(db, obj_in=cert_in)
    # A validated certification is worth +1.5 in the barème.
    await refresh_member_score(db, cert.member_id)
    return cert


@router.get("/{cert_id}", response_model=CertificationResponse)
async def get_certification(
    cert_id: int,
    db: AsyncSession = Depends(get_db),
):
    cert = await certification_crud.get(db, cert_id)
    if not cert:
        raise HTTPException(status_code=404, detail="Certification not found")
    return cert


@router.put("/{cert_id}", response_model=CertificationResponse)
async def update_certification(
    cert_id: int,
    cert_in: CertificationUpdate,
    db: AsyncSession = Depends(get_db),
):
    cert = await certification_crud.get(db, cert_id)
    if not cert:
        raise HTTPException(status_code=404, detail="Certification not found")
    cert = await certification_crud.update(db, db_obj=cert, obj_in=cert_in)
    # toggling validee changes the points (validated only counts).
    await refresh_member_score(db, cert.member_id)
    return cert


@router.delete("/{cert_id}", status_code=204)
async def delete_certification(
    cert_id: int,
    db: AsyncSession = Depends(get_db),
):
    cert = await certification_crud.remove(db, id=cert_id)
    if not cert:
        raise HTTPException(status_code=404, detail="Certification not found")
    await refresh_member_score(db, cert.member_id)
