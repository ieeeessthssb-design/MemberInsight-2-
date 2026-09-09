"""Audit trail service — append-only recording of officer actions.

Every sensitive action (login, logout, member/event CRUD, admin decisions)
writes one ``AuditLog`` row so the super admin can review activity in the
admin dashboard with filtering by officer, action and date range.
"""
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.models import AuditLog, Officer


async def log_action(
    db: AsyncSession,
    *,
    officer: Officer | None,
    action: str,
    target: str | None = None,
    detail: str | None = None,
) -> None:
    """Record one action. Never raises — auditing must not break requests."""
    try:
        db.add(
            AuditLog(
                officer_id=officer.id if officer else None,
                officer_email=officer.email if officer else "anonymous",
                action=action,
                target=target,
                detail=(detail or None) and str(detail)[:500],
            )
        )
        await db.flush()
    except Exception:  # pragma: no cover — audit failures must not 500 routes
        await db.rollback()


async def list_logs(
    db: AsyncSession,
    *,
    officer_id: str | None = None,
    action: str | None = None,
    since: datetime | None = None,
    until: datetime | None = None,
    skip: int = 0,
    limit: int = 100,
) -> list[AuditLog]:
    """Filtered audit trail, newest first."""
    stmt = select(AuditLog)
    if officer_id:
        stmt = stmt.where(AuditLog.officer_id == officer_id)
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if since:
        stmt = stmt.where(AuditLog.created_at >= since)
    if until:
        stmt = stmt.where(AuditLog.created_at <= until)
    stmt = stmt.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(stmt)
    return list(result.scalars().all())
