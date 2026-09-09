"""Officer authentication routes (JWT + RBAC).

- ``POST /register`` — admin-only: create a new officer.
- ``POST /login`` — public: exchange email/password for a JWT.
- ``GET /me`` — authenticated: current officer profile.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_current_officer, get_db, require_admin
from src.api.models import Officer
from src.api.schemas.officer import (
    LoginRequest,
    OfficerCreate,
    OfficerResponse,
    TokenResponse,
)
from src.api.security import create_access_token, hash_password, verify_password
from src.api.services import audit

router = APIRouter()


@router.post("/register", response_model=OfficerResponse, status_code=201)
async def register_officer(
    officer_in: OfficerCreate,
    db: AsyncSession = Depends(get_db),
    current: Officer = Depends(require_admin),
):
    """Create a new officer (admin only)."""
    existing = (
        await db.execute(
            select(Officer).where(Officer.email == officer_in.email)
        )
    ).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    officer = Officer(
        email=officer_in.email,
        password_hash=hash_password(officer_in.password),
        nom=officer_in.nom,
        role=officer_in.role,
    )
    db.add(officer)
    await db.commit()
    await db.refresh(officer)
    await audit.log_action(
        db,
        officer=current,
        action="officer.created",
        target=f"officer:{officer.id}",
        detail=officer.email,
    )
    await db.commit()
    return officer


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """Exchange valid officer credentials for a JWT access token."""
    officer = (
        await db.execute(
            select(Officer).where(
                Officer.email == credentials.email.strip().lower()
            )
        )
    ).scalar_one_or_none()

    if officer is None or not verify_password(
        credentials.password, officer.password_hash
    ):
        await audit.log_action(
            db,
            officer=None,
            action="login.failed",
            target=f"email:{credentials.email.strip().lower()[:100]}",
        )
        raise HTTPException(status_code=401, detail="Invalid email or password")

    await audit.log_action(
        db,
        officer=officer,
        action="login",
    )
    return TokenResponse(access_token=create_access_token(str(officer.id)))


@router.get("/me", response_model=OfficerResponse)
async def me(current: Officer = Depends(get_current_officer)):
    """Return the profile of the authenticated officer."""
    return current


@router.post("/logout")
async def logout(
    db: AsyncSession = Depends(get_db),
    current: Officer = Depends(get_current_officer),
):
    """Record a logout event (JWTs are stateless; the client drops the token)."""
    await audit.log_action(db, officer=current, action="logout")
    return {"detail": "logged out"}