import uuid
from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.database import Base


class Certification(Base):
    __tablename__ = "certifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("members.id", ondelete="CASCADE"), nullable=False, index=True
    )
    nom: Mapped[str] = mapped_column(String(200), nullable=False)
    date_obtention: Mapped[date] = mapped_column(Date, nullable=False)
    validee: Mapped[bool] = mapped_column(Boolean, default=False)

    # Relationships
    member: Mapped["Member"] = relationship("Member", back_populates="certifications")

    def __repr__(self) -> str:
        return f"<Certification {self.nom}>"
