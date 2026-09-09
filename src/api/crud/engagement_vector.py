from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud.base import CRUDBase
from src.api.models.engagement_vector import EngagementVector
from src.api.schemas.engagement_vector import EngagementVectorResponse  # noqa: F401


class CRUDEngagementVector(CRUDBase[EngagementVector, object, object]):
    async def upsert(self, db: AsyncSession, *, obj_in: EngagementVector) -> EngagementVector:
        """Insert or update the row for (member_id, date_calcul)."""
        existing = (
            await db.execute(
                select(EngagementVector).where(
                    EngagementVector.member_id == obj_in.member_id,
                    EngagementVector.date_calcul == obj_in.date_calcul,
                )
            )
        ).scalar_one_or_none()
        if existing:
            for field in (
                "v_activity", "v_contribution", "v_learning", "v_consistency",
                "v_tenure", "penalty", "composite", "segment", "risk_pct",
            ):
                setattr(existing, field, getattr(obj_in, field))
            db.add(existing)
            await db.flush()
            return existing
        db.add(obj_in)
        await db.flush()
        return obj_in

    async def get_latest_for_member(self, db: AsyncSession, member_id: UUID) -> EngagementVector | None:
        result = await db.execute(
            select(EngagementVector)
            .where(EngagementVector.member_id == member_id)
            .order_by(EngagementVector.date_calcul.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_latest_all(self, db: AsyncSession) -> list[EngagementVector]:
        """Latest vector row per member (the live analytics cache)."""
        max_date = (
            select(EngagementVector.member_id, func.max(EngagementVector.date_calcul).label("maxd"))
            .group_by(EngagementVector.member_id)
            .subquery()
        )
        stmt = (
            select(EngagementVector)
            .join(max_date, (max_date.c.member_id == EngagementVector.member_id)
                  & (max_date.c.maxd == EngagementVector.date_calcul))
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    async def segment_counts(self, db: AsyncSession) -> list[dict]:
        rows = await self.get_latest_all(db)
        counts: dict[str, int] = {}
        for r in rows:
            counts[r.segment] = counts.get(r.segment, 0) + 1
        return [{"label": k, "count": v} for k, v in sorted(counts.items())]


engagement_vector_crud = CRUDEngagementVector(EngagementVector)
