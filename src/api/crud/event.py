from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.api.crud.base import CRUDBase
from src.api.models.event import Event
from src.api.models.participation import EventParticipation
from src.api.schemas.event import EventCreate, EventUpdate


class CRUDEvent(CRUDBase[Event, EventCreate, EventUpdate]):
    async def get(self, db: AsyncSession, id: int) -> Event | None:
        """Get event with participations loaded."""
        result = await db.execute(
            select(Event)
            .options(selectinload(Event.participations))
            .where(Event.id == id)
        )
        return result.unique().scalar_one_or_none()

    async def get_by_type(
        self, db: AsyncSession, *, event_type: str, skip: int = 0, limit: int = 100
    ) -> list[Event]:
        """Get events filtered by type."""
        result = await db.execute(
            select(Event)
            .where(Event.type == event_type)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_participants(self, db: AsyncSession, event_id: int) -> list[EventParticipation]:
        """Get all participants for an event."""
        result = await db.execute(
            select(EventParticipation).where(EventParticipation.event_id == event_id)
        )
        return list(result.scalars().all())


event_crud = CRUDEvent(Event)
