from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud.base import CRUDBase
from src.api.models.skill import Skill, MemberSkill
from src.api.schemas.skill import SkillCreate, SkillUpdate


class CRUDSkill(CRUDBase[Skill, SkillCreate, SkillUpdate]):
    async def get_by_name(self, db: AsyncSession, *, name: str) -> Skill | None:
        """Get skill by name."""
        result = await db.execute(
            select(Skill).where(Skill.nom == name)
        )
        return result.scalar_one_or_none()

    async def add_member_skill(
        self, db: AsyncSession, *, member_id: str, skill_id: int
    ) -> MemberSkill:
        """Associate a skill with a member."""
        ms = MemberSkill(member_id=member_id, skill_id=skill_id)
        db.add(ms)
        await db.flush()
        return ms

    async def remove_member_skill(
        self, db: AsyncSession, *, member_id: str, skill_id: int
    ) -> bool:
        """Remove a skill association from a member."""
        result = await db.execute(
            select(MemberSkill).where(
                MemberSkill.member_id == member_id,
                MemberSkill.skill_id == skill_id,
            )
        )
        ms = result.scalar_one_or_none()
        if ms:
            await db.delete(ms)
            await db.flush()
            return True
        return False


skill_crud = CRUDSkill(Skill)
