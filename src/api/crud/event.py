from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from src.api.crud.base import CRUDBase
from src.api.models.event import Event
from src.api.models.participation import EventParticipation
from src.api.schemas.event import EventCreate, EventUpdate
from src.api.services.slugs import derive_event_slug


class CRUDEvent(CRUDBase[Event, EventCreate, EventUpdate]):
    async def get_multi(
        self, db: AsyncSession, *, skip: int = 0, limit: int = 100
    ) -> list[Event]:
        """Get events, newest (highest id) first."""
        result = await db.execute(
            select(Event).order_by(Event.id.desc()).offset(skip).limit(limit)
        )
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, *, obj_in: EventCreate) -> Event:
        """Create an event and derive its stable URL slug.

        The slug is computed before the INSERT because the autoincrement id
        only exists after flush, and the slug column is NOT NULL.
        """
        db_obj = Event(**obj_in.model_dump())
        db_obj.slug = derive_event_slug(db_obj.titre)
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj

    async def get_by_slug(self, db: AsyncSession, slug: str) -> Event | None:
        """Get an event by its URL slug."""
        result = await db.execute(select(Event).where(Event.slug == slug))
        return result.scalar_one_or_none()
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
        """Get events filtered by type, newest (highest id) first."""
        result = await db.execute(
            select(Event)
            .where(Event.type == event_type)
            .order_by(Event.id.desc())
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
