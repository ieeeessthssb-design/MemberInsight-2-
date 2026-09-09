import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.api.crud.base import CRUDBase
from src.api.models.member import Member
from src.api.models.skill import MemberSkill, Skill
from src.api.models.certification import Certification
from src.api.models.engagement import EngagementScore
from src.api.schemas.member import ExtendedMemberQuery, MemberCreate, MemberUpdate, MemberResponse
from src.api.services.slugs import derive_member_slug


class CRUDMember(CRUDBase[Member, MemberCreate, MemberUpdate]):
    async def create(self, db: AsyncSession, *, obj_in: MemberCreate) -> Member:
        """Create a member and derive its stable URL slug.

        The UUID is generated eagerly (instead of via the column default at
        flush) because the slug embeds its first 8 hex chars and must be set
        before the INSERT — the slug column is NOT NULL.
        """
        db_obj = Member(**obj_in.model_dump())
        db_obj.id = uuid.uuid4()
        db_obj.slug = derive_member_slug(db_obj.id, db_obj.prenom, db_obj.nom)
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def get_by_slug(self, db: AsyncSession, slug: str) -> Member | None:
        """Get a member by its URL slug."""
        result = await db.execute(select(Member).where(Member.slug == slug))
        return result.scalar_one_or_none()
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

    @staticmethod
    def _apply_filters(
        stmt: select, q: ExtendedMemberQuery, skills_exact: list[str] | None = None
    ):
        """Build ``WHERE`` clauses from Phase-E filters."""
        if q.annee:
            stmt = stmt.where(Member.annee == q.annee)
        if q.specialite:
            stmt = stmt.where(Member.specialite.ilike(q.specialite))
        if q.status:
            want = q.status.strip().lower() == "active"
            stmt = stmt.where(Member.is_active == want)
        if q.search:
            pat = q.search.strip().lower()
            if len(pat) < 3:
                # short search -> prefix-only on trimmed name or email
                cls = Member
                # Since SQLAlchemy doesn't offer method chaining on ilike, use
                # the simpler approach: case-insensitive substring search.
                stmt = stmt.where(
                    (Member.nom.ilike(f"%{pat}%")) |
                    (Member.email.ilike(f"%{pat}%"))
                )
            else:
                stmt = stmt.where(
                    (Member.nom.ilike(f"%{pat}%")) |
                    (Member.email.ilike(f"%{pat}%"))
                )
        if skills_exact:
            # intersection: member must have ALL of those skills
            # Use EXISTS for each skill, combined with AND.
            from sqlalchemy import and_, exists
            skill_id_seq = [row[0] for row in skills_exact]
            clauses = [
                exists(
                    select(1).where(
                        and_(
                            MemberSkill.member_id == Member.id,
                            MemberSkill.skill_id.in_(skill_id_seq),
                        )
                    )
                )
                for _ in skills_exact
            ]
            stmt = stmt.where(and_(*clauses)) if clauses else stmt
        return stmt

    async def search_multi(
        self,
        db: AsyncSession,
        q: ExtendedMemberQuery,
        skip: int = 0,
        limit: int = 100,
    ) -> list[MemberResponse]:
        """List members with the Phase-E combinable filters."""
        stmt = select(Member).options(
            selectinload(Member.skills),
            selectinload(Member.certifications),
            selectinload(Member.engagement_scores),
        )

        # De-duplicate skills input, normalise skill names to IDs via Skill.
        skills_exact: list[str] | None = None
        if q.skills:
            raw = [s.strip() for s in q.skills.split(",") if s.strip()]
            if raw:
                rows = await db.execute(
                    select(Skill.id).where(Skill.nom.in_(raw))
                )
                ids = [r[0] for r in rows.fetchall()]
                if ids:
                    skills_exact = [str(id) for id in ids]

        stmt = CRUDMember._apply_filters(stmt, q, skills_exact=skills_exact)
        if q.active_only:
            stmt = stmt.where(Member.is_active == True)

        stmt = stmt.offset(skip).limit(limit)
        members = (await db.execute(stmt)).unique().scalars().all()
        return [MemberResponse.model_validate(m) for m in members]


member_crud = CRUDMember(Member)
