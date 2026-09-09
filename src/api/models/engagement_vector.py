import uuid

from sqlalchemy import Date, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.api.database import Base


class EngagementVector(Base):
    """v2 analytics cache per member (ADR-0002: computed offline, read-only here).

    One row per member per calculation date — the latest row is the live value.
    """

    __tablename__ = "engagement_vectors"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("members.id", ondelete="CASCADE"), nullable=False, index=True
    )
    date_calcul: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)

    # Five 0-10 vectors + penalty + composite.
    v_activity: Mapped[float] = mapped_column(nullable=False)
    v_contribution: Mapped[float] = mapped_column(nullable=False)
    v_learning: Mapped[float] = mapped_column(nullable=False)
    v_consistency: Mapped[float] = mapped_column(nullable=False)
    v_tenure: Mapped[float] = mapped_column(nullable=False)
    penalty: Mapped[float] = mapped_column(nullable=False)
    composite: Mapped[float] = mapped_column(nullable=False, index=True)

    segment: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    risk_pct: Mapped[float] = mapped_column(nullable=False)

    __table_args__ = (
        UniqueConstraint("member_id", "date_calcul", name="uq_vectors_member_date"),
    )

    def __repr__(self) -> str:
        return f"<EngagementVector member={self.member_id} composite={self.composite}>"
