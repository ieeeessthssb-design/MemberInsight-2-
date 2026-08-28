import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Float
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.database import Base


class EngagementScore(Base):
    __tablename__ = "engagement_scores"

    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("members.id", ondelete="CASCADE"), primary_key=True
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    date_calcul: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    details: Mapped[dict] = mapped_column(JSON, nullable=True)  # {events: int, certifications: int, applications: int}

    # Relationships
    member: Mapped["Member"] = relationship("Member", back_populates="engagement_scores")

    def __repr__(self) -> str:
        return f"<EngagementScore member={self.member_id} score={self.score}>"
