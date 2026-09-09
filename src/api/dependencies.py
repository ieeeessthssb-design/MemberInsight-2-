from collections.abc import AsyncGenerator
import uuid

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.database import async_session_factory
from src.api.models import Officer
from src.api.security import decode_token

bearer_scheme = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield an async database session, ensuring proper cleanup."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_current_officer(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Officer:
    """Resolve the authenticated officer from the Bearer JWT (401 otherwise)."""
    if credentials is None:
        raise HTTPException(status_code=401, detail="Not authenticated")

    officer_id = decode_token(credentials.credentials)
    if officer_id is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    try:
        parsed_id = uuid.UUID(officer_id)
    except (ValueError, AttributeError):
        raise HTTPException(status_code=401, detail="Invalid token subject")

    officer = (
        await db.execute(select(Officer).where(Officer.id == parsed_id))
    ).scalar_one_or_none()
    if officer is None:
        raise HTTPException(status_code=401, detail="Officer not found")
    return officer


async def require_officer(current: Officer = Depends(get_current_officer)) -> Officer:
    """RBAC gate: any authenticated officer (default for member-data routes)."""
    return current


async def require_admin(current: Officer = Depends(get_current_officer)) -> Officer:
    """RBAC gate: admin or super_admin (officer management)."""
    if current.role not in {"admin", "super_admin"}:
        raise HTTPException(status_code=403, detail="Admin role required")
    return current


async def require_super_admin(current: Officer = Depends(get_current_officer)) -> Officer:
    """RBAC gate: super_admin only (registrations, audit, predefined data)."""
    if current.role != "super_admin":
        raise HTTPException(status_code=403, detail="Super admin role required")
    return current