import uuid

from sqlalchemy import ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.api.database import Base


class Skill(Base):
    __tablename__ = "skills"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nom: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    # Relationships
    members: Mapped[list["MemberSkill"]] = relationship(
        "MemberSkill", back_populates="skill", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Skill {self.nom}>"


class MemberSkill(Base):
    __tablename__ = "member_skill"

    member_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("members.id", ondelete="CASCADE"), primary_key=True
    )
    skill_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("skills.id", ondelete="CASCADE"), primary_key=True
    )

    # Relationships
    member: Mapped["Member"] = relationship("Member", back_populates="skills")
    skill: Mapped["Skill"] = relationship("Skill", back_populates="members")

    def __repr__(self) -> str:
        return f"<MemberSkill member={self.member_id} skill={self.skill_id}>"
