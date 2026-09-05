import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Float, Integer
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.database import Base


class EngagementScore(Base):
    """A member's engagement score at a given calculation date.

    Scores are derived data (never entered manually): the scoring pipeline
    (src/datascience_partie/scoring.py) computes them from the raw data and
    appends a new row per recalculation, so ``member_id`` is NOT unique and
    ``date_calcul`` preserves the score history over time (ADR-0002).
    """

    __tablename__ = "engagement_scores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("members.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    date_calcul: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    details: Mapped[dict] = mapped_column(JSON, nullable=True)  # barème breakdown

    # Relationships
    member: Mapped["Member"] = relationship(
        "Member", back_populates="engagement_scores"
    )

    def __repr__(self) -> str:
        return f"<EngagementScore member={self.member_id} score={self.score}>"
