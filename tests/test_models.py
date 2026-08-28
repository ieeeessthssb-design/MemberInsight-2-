"""
Integration tests for SQLAlchemy model relationships.
"""
import uuid
from datetime import date

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from src.api.config import get_settings
from src.api.models import (
    Member, Skill, MemberSkill,
    Event, EventParticipation, TravelGrantApplication, EngagementScore,
)

settings = get_settings()


async def query_info(sql: str) -> list:
    """Run a read-only information_schema query with a fresh connection."""
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    try:
        async with engine.connect() as conn:
            result = await conn.execute(text(sql))
            rows = list(result)
            await conn.commit()
            return rows
    finally:
        await engine.dispose()


class TestModelTableMapping:
    def test_member_table(self):
        assert Member.__tablename__ == "members"

    def test_skill_table(self):
        assert Skill.__tablename__ == "skills"

    def test_member_skill_table(self):
        assert MemberSkill.__tablename__ == "member_skill"

    def test_certification_table(self):
        from src.api.models import Certification
        assert Certification.__tablename__ == "certifications"

    def test_event_table(self):
        assert Event.__tablename__ == "events"

    def test_participation_table(self):
        assert EventParticipation.__tablename__ == "event_participation"

    def test_travel_grant_table(self):
        assert TravelGrantApplication.__tablename__ == "travel_grant_applications"

    def test_engagement_table(self):
        assert EngagementScore.__tablename__ == "engagement_scores"


class TestModelColumns:
    @pytest.mark.asyncio
    async def test_members_columns(self):
        rows = await query_info(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'members' ORDER BY ordinal_position"
        )
        cols = {row[0] for row in rows}
        expected = {"id", "nom", "prenom", "email", "annee", "specialite", "date_adhesion", "is_active"}
        assert expected.issubset(cols)

    @pytest.mark.asyncio
    async def test_skills_columns(self):
        rows = await query_info(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'skills'"
        )
        cols = {row[0] for row in rows}
        assert "id" in cols
        assert "nom" in cols

    @pytest.mark.asyncio
    async def test_events_columns(self):
        rows = await query_info(
            "SELECT column_name FROM information_schema.columns WHERE table_name = 'events'"
        )
        cols = {row[0] for row in rows}
        assert "id" in cols
        assert "titre" in cols
        assert "date" in cols
        assert "type" in cols


class TestForeignKeyConstraints:
    @pytest.mark.asyncio
    async def test_foreign_keys_exist(self):
        rows = await query_info("""
            SELECT tc.table_name, kcu.column_name, ccu.table_name AS references_table
            FROM information_schema.table_constraints tc
            JOIN information_schema.key_column_usage kcu
                ON tc.constraint_name = kcu.constraint_name
            JOIN information_schema.constraint_column_usage ccu
                ON tc.constraint_name = ccu.constraint_name
            WHERE tc.constraint_type = 'FOREIGN KEY'
            ORDER BY tc.table_name
        """)
        fks = [(row[0], row[1], row[2]) for row in rows]
        member_fks = [fk for fk in fks if fk[2] == "members"]
        assert len(member_fks) >= 4

    @pytest.mark.asyncio
    async def test_cascade_delete_member_cascades(self, db_session: AsyncSession):
        member = Member(
            id=uuid.uuid4(), nom="Cascade", prenom="Test",
            email=f"cascade.{uuid.uuid4().hex[:6]}@test.com",
            annee="1A", specialite="AI", date_adhesion=date(2024, 1, 1)
        )
        db_session.add(member)
        await db_session.flush()

        skill = Skill(nom=f"CascadeSkill_{uuid.uuid4().hex[:8]}")
        db_session.add(skill)
        await db_session.flush()

        ms = MemberSkill(member_id=member.id, skill_id=skill.id)
        db_session.add(ms)
        await db_session.flush()

        result = await db_session.execute(
            text(f"SELECT COUNT(*) FROM member_skill WHERE member_id = '{member.id}'")
        )
        assert result.scalar() == 1

        await db_session.delete(member)
        await db_session.flush()

        result = await db_session.execute(
            text(f"SELECT COUNT(*) FROM member_skill WHERE member_id = '{member.id}'")
        )
        assert result.scalar() == 0


class TestUniqueConstraints:
    @pytest.mark.asyncio
    async def test_member_email_unique(self, db_session: AsyncSession, seeded_member: Member):
        from sqlalchemy.exc import IntegrityError
        duplicate = Member(
            id=uuid.uuid4(), nom="Dup", prenom="Test",
            email=seeded_member.email,
            annee="1A", specialite="AI", date_adhesion=date(2024, 1, 1)
        )
        db_session.add(duplicate)
        with pytest.raises(IntegrityError):
            await db_session.flush()
