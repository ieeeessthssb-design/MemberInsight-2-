import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.api.database import Base


class RegistrationRequest(Base):
    """An officer access application awaiting super-admin review.

    Lifecycle: pending -> accepted | rejected. On acceptance an Officer row
    is created (role ``officer``); the request keeps a link to the created
    officer for traceability.
    """

    __tablename__ = "registration_requests"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    prenom: Mapped[str] = mapped_column(String(100), nullable=False)
    # Plain contact info — the applicant does NOT choose a password here.
    # A password is set at first login after acceptance (or by the admin).
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(
        String(10), nullable=False, server_default="pending", index=True
    )  # pending | accepted | rejected
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    decided_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("officers.id", ondelete="SET NULL"), nullable=True
    )
    created_officer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("officers.id", ondelete="SET NULL"), nullable=True
    )

    def __repr__(self) -> str:
        return f"<RegistrationRequest {self.email} ({self.status})>"


class AuditLog(Base):
    """Append-only trail of officer actions (logins, CRUD, admin decisions).

    Visible to super admins in the audit dashboard with filtering by
    officer, action, and date range.
    """

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    officer_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("officers.id", ondelete="SET NULL"), nullable=True
    )
    officer_email: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(60), index=True, nullable=False)
    # e.g. "member:abc123", "registration:def...", "skill:4"
    target: Mapped[str | None] = mapped_column(String(120), nullable=True)
    detail: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False, index=True
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.officer_email} {self.action} {self.target or ''}>"
