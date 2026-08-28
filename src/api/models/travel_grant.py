import uuid
from datetime import date

from sqlalchemy import Date, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.database import Base


class TravelGrantApplication(Base):
    __tablename__ = "travel_grant_applications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("members.id", ondelete="CASCADE"), nullable=False, index=True
    )
    date_soumission: Mapped[date] = mapped_column(Date, nullable=False)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="Pending")  # Pending, Approved, Rejected

    # Relationships
    member: Mapped["Member"] = relationship("Member", back_populates="travel_grants")

    def __repr__(self) -> str:
        return f"<TravelGrantApplication id={self.id} status={self.statut}>"
