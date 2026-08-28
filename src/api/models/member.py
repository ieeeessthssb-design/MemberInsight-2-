import uuid
from datetime import date

from sqlalchemy import Boolean, Date, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.database import Base


class Member(Base):
    __tablename__ = "members"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    prenom: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    annee: Mapped[str] = mapped_column(String(5), nullable=False)  # 1A-5A
    specialite: Mapped[str] = mapped_column(String(50), nullable=False)
    date_adhesion: Mapped[date] = mapped_column(Date, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # Relationships
    skills: Mapped[list["MemberSkill"]] = relationship(
        "MemberSkill", back_populates="member", cascade="all, delete-orphan"
    )
    certifications: Mapped[list["Certification"]] = relationship(
        "Certification", back_populates="member", cascade="all, delete-orphan"
    )
    participations: Mapped[list["EventParticipation"]] = relationship(
        "EventParticipation", back_populates="member", cascade="all, delete-orphan"
    )
    travel_grants: Mapped[list["TravelGrantApplication"]] = relationship(
        "TravelGrantApplication", back_populates="member", cascade="all, delete-orphan"
    )
    engagement_scores: Mapped[list["EngagementScore"]] = relationship(
        "EngagementScore", back_populates="member", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Member {self.prenom} {self.nom}>"
