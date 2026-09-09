from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud.base import CRUDBase
from src.api.models.engagement import EngagementScore
from src.api.schemas.engagement import EngagementCreate, EngagementUpdate


class CRUDEngagement(CRUDBase[EngagementScore, EngagementCreate, EngagementUpdate]):
    async def get_by_member(self, db: AsyncSession, member_id: str) -> EngagementScore | None:
        """Get latest engagement score for a member."""
        result = await db.execute(
            select(EngagementScore)
            .where(EngagementScore.member_id == member_id)
            .order_by(EngagementScore.date_calcul.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def create(self, db: AsyncSession, *, member_id: str, obj_in: EngagementCreate) -> EngagementScore:
        """Create engagement score with member_id from URL."""
        db_obj = EngagementScore(
            member_id=member_id,
            score=obj_in.score,
            date_calcul=datetime.utcnow(),
            details=obj_in.details,
        )
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj


engagement_crud = CRUDEngagement(EngagementScore)
