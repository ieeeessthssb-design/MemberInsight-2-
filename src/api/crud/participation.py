from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud.base import CRUDBase
from src.api.models.participation import EventParticipation
from src.api.schemas.participation import ParticipationCreate, ParticipationUpdate


class CRUDParticipation(CRUDBase[EventParticipation, ParticipationCreate, ParticipationUpdate]):
    async def get(self, db: AsyncSession, id: tuple) -> EventParticipation | None:
        """Get participation by composite key (member_id, event_id)."""
        member_id, event_id = id
        result = await db.execute(
            select(EventParticipation).where(
                EventParticipation.member_id == member_id,
                EventParticipation.event_id == event_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_by_member(
        self, db: AsyncSession, *, member_id: str, skip: int = 0, limit: int = 100
    ) -> list[EventParticipation]:
        """Get all event participations for a member."""
        result = await db.execute(
            select(EventParticipation)
            .where(EventParticipation.member_id == member_id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_event(
        self, db: AsyncSession, *, event_id: int, skip: int = 0, limit: int = 100
    ) -> list[EventParticipation]:
        """Get all member participations for an event."""
        result = await db.execute(
            select(EventParticipation)
            .where(EventParticipation.event_id == event_id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, *, member_id: str, obj_in: ParticipationCreate) -> EventParticipation:
        """Create participation with member_id from URL."""
        db_obj = EventParticipation(
            member_id=member_id,
            event_id=obj_in.event_id,
            role=obj_in.role,
            date=obj_in.date,
        )
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def remove(self, db: AsyncSession, *, member_id: str, event_id: int) -> EventParticipation | None:
        """Remove participation by composite key."""
        obj = await self.get(db, (member_id, event_id))
        if obj:
            await db.delete(obj)
            await db.flush()
        return obj


participation_crud = CRUDParticipation(EventParticipation)
