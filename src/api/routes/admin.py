"""Registration + super-admin routes.

- ``POST /auth/register``            — public: submit an access application
- ``GET  /auth/register/status``     — public (email-keyed): application status
- ``GET  /admin/registrations``      — super admin: list applications
- ``POST /admin/registrations/{id}/decision`` — accept (creates officer) / reject
- ``GET  /admin/audit``              — super admin: filtered audit trail
- ``GET/POST/DELETE /admin/specialties`` — super admin: predefined specialties
"""
import uuid
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, require_super_admin
from src.api.models import Officer, RegistrationRequest, Specialty
from src.api.schemas.registration import (
    AuditLogResponse,
    RegistrationCreate,
    RegistrationDecision,
    RegistrationResponse,
    SpecialtyCreate,
    SpecialtyResponse,
)
from src.api.security import hash_password
from src.api.services import audit

router = APIRouter()
# Public routes live on their own router so main.py can mount them without
# authentication (the /admin router requires the super_admin role).
public_router = APIRouter()

VALID_STATUSES = {"pending", "accepted", "rejected"}


async def _email_taken(db: AsyncSession, email: str) -> bool:
    """True if the email exists as an officer OR a pending/accepted request."""
    officer = (
        await db.execute(select(Officer).where(Officer.email == email))
    ).scalar_one_or_none()
    if officer:
        return True
    existing = (
        await db.execute(
            select(RegistrationRequest).where(
                RegistrationRequest.email == email,
                RegistrationRequest.status.in_(["pending", "accepted"]),
            )
        )
    ).scalar_one_or_none()
    return existing is not None


@public_router.post("/apply", response_model=RegistrationResponse, status_code=201)
async def submit_registration(
    payload: RegistrationCreate,
    db: AsyncSession = Depends(get_db),
):
    """Public: an officer applicant sends their info to the super admin."""
    email = payload.email.strip().lower()
    if await _email_taken(db, email):
        raise HTTPException(status_code=409, detail="Email already registered or pending")

    request = RegistrationRequest(
        email=email,
        nom=payload.nom,
        prenom=payload.prenom,
        password_hash=hash_password(payload.password),
    )
    db.add(request)
    await db.flush()
    await audit.log_action(
        db,
        officer=None,
        action="registration.submitted",
        target=f"registration:{request.id}",
        detail=f"{payload.prenom} {payload.nom} <{email}>",
    )
    await db.refresh(request)
    return request


@public_router.get("/apply/status", response_model=RegistrationResponse)
async def registration_status(
    email: str = Query(...),
    db: AsyncSession = Depends(get_db),
):
    """Public: poll an application's status by email (no token needed)."""
    request = (
        await db.execute(
            select(RegistrationRequest).where(
                RegistrationRequest.email == email.strip().lower()
            )
        )
    ).scalar_one_or_none()
    if request is None:
        # Do not leak which emails exist: a missing email looks like "pending".
        return RegistrationResponse(
            id=uuid.uuid4(),
            email=email,
            nom="",
            prenom="",
            status="pending",
            created_at=datetime.now(),
        )
    return request


@router.get("/registrations", response_model=list[RegistrationResponse])
async def list_registrations(
    status: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    current: Officer = Depends(require_super_admin),
):
    """Super admin: all access applications (optionally filtered by status)."""
    stmt = select(RegistrationRequest).order_by(RegistrationRequest.created_at.desc())
    if status:
        if status not in VALID_STATUSES:
            raise HTTPException(status_code=422, detail="Unknown status filter")
        stmt = stmt.where(RegistrationRequest.status == status)
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.post("/registrations/{request_id}/decision", response_model=RegistrationResponse)
async def decide_registration(
    request_id: uuid.UUID,
    decision: RegistrationDecision,
    db: AsyncSession = Depends(get_db),
    current: Officer = Depends(require_super_admin),
):
    """Super admin: accept (creates an officer account) or reject an application.

    Returns the updated request with its new status.
    """
    request = (
        await db.execute(
            select(RegistrationRequest).where(RegistrationRequest.id == request_id)
        )
    ).scalar_one_or_none()
    if request is None:
        raise HTTPException(status_code=404, detail="Registration request not found")
    if request.status != "pending":
        raise HTTPException(
            status_code=409,
            detail=f"Request already {request.status}",
        )

    request.status = "accepted" if decision.decision == "accept" else "rejected"
    request.decided_at = datetime.now()
    request.decided_by = current.id

    created_officer = None
    if decision.decision == "accept":
        created_officer = Officer(
            email=request.email,
            password_hash=request.password_hash,
            nom=request.nom,
            role="officer",
        )
        db.add(created_officer)
        await db.flush()
        request.created_officer_id = created_officer.id

    await audit.log_action(
        db,
        officer=current,
        action=f"registration.{request.status}",
        target=f"registration:{request.id}",
        detail=request.email,
    )
    await db.refresh(request)
    return request


@router.get("/audit", response_model=list[AuditLogResponse])
async def list_audit(
    officer_id: uuid.UUID | None = Query(None),
    action: str | None = Query(None),
    since: date | None = Query(None),
    until: date | None = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
    current: Officer = Depends(require_super_admin),
):
    """Super admin: audit trail filtered by officer, action, and date range."""
    since_dt = datetime.combine(since, time.min) if since else None
    until_dt = (
        datetime.combine(until + timedelta(days=1), time.min) if until else None
    )
    rows = await audit.list_logs(
        db,
        officer_id=str(officer_id) if officer_id else None,
        action=action,
        since=since_dt,
        until=until_dt,
        skip=skip,
        limit=limit,
    )
    return rows


@router.get("/specialties", response_model=list[SpecialtyResponse])
async def list_specialties(
    db: AsyncSession = Depends(get_db),
    current: Officer = Depends(require_super_admin),
):
    return list((await db.execute(select(Specialty).order_by(Specialty.nom))).scalars().all())


@router.post("/specialties", response_model=SpecialtyResponse, status_code=201)
async def create_specialty(
    payload: SpecialtyCreate,
    db: AsyncSession = Depends(get_db),
    current: Officer = Depends(require_super_admin),
):
    existing = (
        await db.execute(select(Specialty).where(Specialty.nom == payload.nom.strip()))
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Specialty already exists")
    row = Specialty(nom=payload.nom.strip())
    db.add(row)
    await db.flush()
    await audit.log_action(
        db,
        officer=current,
        action="specialty.created",
        target=f"specialty:{row.id}",
        detail=row.nom,
    )
    await db.refresh(row)
    return row


@router.delete("/specialties/{specialty_id}", status_code=204)
async def delete_specialty(
    specialty_id: int,
    db: AsyncSession = Depends(get_db),
    current: Officer = Depends(require_super_admin),
):
    row = (
        await db.execute(select(Specialty).where(Specialty.id == specialty_id))
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Specialty not found")
    await db.delete(row)
    await audit.log_action(
        db,
        officer=current,
        action="specialty.deleted",
        target=f"specialty:{specialty_id}",
        detail=row.nom,
    )
