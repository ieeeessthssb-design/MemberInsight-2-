import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.api.crud.base import CRUDBase
from src.api.models.member import Member
from src.api.models.skill import MemberSkill
from src.api.models.certification import Certification
from src.api.models.engagement import EngagementScore
from src.api.schemas.member import MemberCreate, MemberUpdate


class CRUDMember(CRUDBase[Member, MemberCreate, MemberUpdate]):
    async def get(self, db: AsyncSession, id: uuid.UUID) -> Member | None:
        """Get member with all relationships loaded."""
        result = await db.execute(
            select(Member)
            .options(
                selectinload(Member.skills),
                selectinload(Member.certifications),
                selectinload(Member.engagement_scores),
            )
            .where(Member.id == id)
        )
        return result.unique().scalar_one_or_none()

    async def get_by_email(self, db: AsyncSession, *, email: str) -> Member | None:
        """Get member by email."""
        result = await db.execute(
            select(Member).where(Member.email == email)
        )
        return result.scalar_one_or_none()

    async def get_active(self, db: AsyncSession, *, skip: int = 0, limit: int = 100) -> list[Member]:
        """Get only active members."""
        result = await db.execute(
            select(Member)
            .where(Member.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_member_skills(self, db: AsyncSession, member_id: uuid.UUID) -> list[MemberSkill]:
        """Get all skills for a member."""
        result = await db.execute(
            select(MemberSkill).where(MemberSkill.member_id == member_id)
        )
        return list(result.scalars().all())

    async def get_member_certifications(self, db: AsyncSession, member_id: uuid.UUID) -> list[Certification]:
        """Get all certifications for a member."""
        result = await db.execute(
            select(Certification).where(Certification.member_id == member_id)
        )
        return list(result.scalars().all())

    async def get_member_scores(self, db: AsyncSession, member_id: uuid.UUID) -> list[EngagementScore]:
        """Get engagement scores for a member."""
        result = await db.execute(
            select(EngagementScore).where(EngagementScore.member_id == member_id)
        )
        return list(result.scalars().all())


member_crud = CRUDMember(Member)
