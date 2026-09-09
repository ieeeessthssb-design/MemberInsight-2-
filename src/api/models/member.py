import uuid
from datetime import date

from sqlalchemy import Boolean, Date, String, Text, event
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.database import Base
from src.api.services.slugs import derive_member_slug


class Member(Base):
    __tablename__ = "members"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    nom: Mapped[str] = mapped_column(String(100), nullable=False)
    prenom: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    # Academic year code (1A/2A/3A/5A) — widened from VARCHAR(5) so the
    # literal label "Graduate" (8 chars) also round-trips instead of a 500.
    annee: Mapped[str] = mapped_column(String(20), nullable=False)  # 1A-5A or 'Graduate'
    specialite: Mapped[str] = mapped_column(String(50), nullable=False)
    date_adhesion: Mapped[date] = mapped_column(Date, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    # Optional profile photo stored as a data URI (base64 — routinely tens of
    # KB, so TEXT; a VARCHAR(500) truncated/failing is the classic trap).
    photo: Mapped[str | None] = mapped_column(Text, nullable=True)
    # Stable URL slug (uuid-prefix + name) for non-guessable profile URLs.
    slug: Mapped[str] = mapped_column(String(120), nullable=False, unique=True, index=True)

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


@event.listens_for(Member, "before_insert")
def _derive_slug(mapper, connection, target: "Member"):
    """Guarantee a slug on every insert path (CRUD, tests, scripts).

    Skipped when the caller already set one (the CRUD layer derives it
    pre-flush with the same rules).
    """
    if not target.slug:
        if not target.id:
            target.id = uuid.uuid4()
        target.slug = derive_member_slug(target.id, target.prenom, target.nom)
