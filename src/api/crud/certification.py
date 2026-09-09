from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud.base import CRUDBase
from src.api.models.certification import Certification
from src.api.schemas.certification import CertificationCreate, CertificationUpdate


class CRUDCertification(CRUDBase[Certification, CertificationCreate, CertificationUpdate]):
    async def get_by_member(
        self, db: AsyncSession, *, member_id: str, skip: int = 0, limit: int = 100
    ) -> list[Certification]:
        """Get certifications for a specific member."""
        result = await db.execute(
            select(Certification)
            .where(Certification.member_id == member_id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_validated(self, db: AsyncSession, *, skip: int = 0, limit: int = 100) -> list[Certification]:
        """Get only validated certifications."""
        result = await db.execute(
            select(Certification)
            .where(Certification.validee == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())


certification_crud = CRUDCertification(Certification)
