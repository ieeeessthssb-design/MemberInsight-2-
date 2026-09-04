import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.database import Base


class EventParticipation(Base):
    __tablename__ = "event_participation"

    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("members.id", ondelete="CASCADE"), primary_key=True
    )
    event_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("events.id", ondelete="CASCADE"), primary_key=True
    )
    role: Mapped[str] = mapped_column(String(50), nullable=False)  # Participant, Volunteer, etc.
    date: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # Relationships
    member: Mapped["Member"] = relationship("Member", back_populates="participations")
    event: Mapped["Event"] = relationship("Event", back_populates="participations")

    def __repr__(self) -> str:
        return f"<EventParticipation member={self.member_id} event={self.event_id}>"
