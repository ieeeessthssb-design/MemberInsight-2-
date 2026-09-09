from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud.base import CRUDBase
from src.api.models.travel_grant import TravelGrantApplication
from src.api.schemas.travel_grant import TravelGrantCreate, TravelGrantUpdate


class CRUDTravelGrant(CRUDBase[TravelGrantApplication, TravelGrantCreate, TravelGrantUpdate]):
    async def get_by_member(
        self, db: AsyncSession, *, member_id: str, skip: int = 0, limit: int = 100
    ) -> list[TravelGrantApplication]:
        """Get travel grant applications for a member."""
        result = await db.execute(
            select(TravelGrantApplication)
            .where(TravelGrantApplication.member_id == member_id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_status(
        self, db: AsyncSession, *, status: str, skip: int = 0, limit: int = 100
    ) -> list[TravelGrantApplication]:
        """Get applications filtered by status."""
        result = await db.execute(
            select(TravelGrantApplication)
            .where(TravelGrantApplication.statut == status)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def create(self, db: AsyncSession, *, member_id: str, obj_in: TravelGrantCreate) -> TravelGrantApplication:
        """Create application with member_id from URL."""
        db_obj = TravelGrantApplication(
            member_id=member_id,
            date_soumission=obj_in.date_soumission,
            statut="Pending",
        )
        db.add(db_obj)
        await db.flush()
        await db.refresh(db_obj)
        return db_obj


travel_grant_crud = CRUDTravelGrant(TravelGrantApplication)
