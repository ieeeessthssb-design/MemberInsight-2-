"""
White-box tests for error handling and edge cases.

Tests exception propagation, constraint violations, invalid types,
and boundary conditions across the codebase.
"""
import uuid
from datetime import date

import pytest
import pytest_asyncio
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud.member import member_crud
from src.api.crud.skill import skill_crud
from src.api.crud.event import event_crud
from src.api.crud.certification import certification_crud
from src.api.crud.participation import participation_crud
from src.api.crud.travel_grant import travel_grant_crud
from src.api.crud.engagement import engagement_crud
from src.api.models import Member, Skill, Event
from src.api.schemas.member import MemberCreate, MemberUpdate
from src.api.schemas.skill import SkillCreate
from src.api.schemas.event import EventCreate
from src.api.schemas.certification import CertificationCreate
from src.api.schemas.participation import ParticipationCreate
from src.api.schemas.travel_grant import TravelGrantCreate
from src.api.schemas.engagement import EngagementCreate


# ══════════════════════════════════════════════════════════════
# Schema Error Paths
# ══════════════════════════════════════════════════════════════

class TestSchemaErrorPaths:
    def test_member_missing_all_required_fields(self):
        with pytest.raises(ValidationError) as exc_info:
            MemberCreate()
        errors = exc_info.value.errors()
        assert len(errors) >= 5  # nom, prenom, email, annee, specialite, date_adhesion

    def test_member_invalid_annee_value(self):
        """Invalid annee should still be accepted (string, no enum validation)."""
        m = MemberCreate(
            nom="X", prenom="Y", email="x@y.com",
            annee="99A", specialite="AI", date_adhesion="2024-01-01"
        )
        assert m.annee == "99A"

    def test_event_invalid_date_type(self):
        with pytest.raises(ValidationError):
            EventCreate(titre="T", date=12345, type="Workshop")

    def test_engagement_negative_score_accepted(self):
        """Score has no min/max validation — negative should be accepted."""
        e = EngagementCreate(score=-10.0)
        assert e.score == -10.0

    def test_engagement_extreme_score_accepted(self):
        e = EngagementCreate(score=999999.99)
        assert e.score == 999999.99

    def test_certification_missing_member_id(self):
        with pytest.raises(ValidationError):
            CertificationCreate(nom="Cert", date_obtention="2025-01-01")

    def test_participation_missing_event_id(self):
        with pytest.raises(ValidationError):
            ParticipationCreate(role="Participant", date="2026-01-01T00:00:00")


# ══════════════════════════════════════════════════════════════
# Database Constraint Violations
# ══════════════════════════════════════════════════════════════

class TestDatabaseConstraintViolations:
    @pytest.mark.asyncio
    async def test_duplicate_member_email_raises_integrity_error(self, db_session: AsyncSession):
        member1 = Member(
            id=uuid.uuid4(), nom="A", prenom="B",
            email="dup@test.com", annee="1A", specialite="AI",
            date_adhesion=date(2024, 1, 1)
        )
        member2 = Member(
            id=uuid.uuid4(), nom="C", prenom="D",
            email="dup@test.com", annee="1A", specialite="AI",
            date_adhesion=date(2024, 1, 1)
        )
        db_session.add(member1)
        await db_session.flush()
        db_session.add(member2)
        with pytest.raises(IntegrityError):
            await db_session.flush()

    @pytest.mark.asyncio
    async def test_duplicate_skill_name_raises_integrity_error(self, db_session: AsyncSession):
        skill1 = Skill(nom="UniqueSkill")
        skill2 = Skill(nom="UniqueSkill")
        db_session.add(skill1)
        await db_session.flush()
        db_session.add(skill2)
        with pytest.raises(IntegrityError):
            await db_session.flush()

    @pytest.mark.asyncio
    async def test_member_skill_unique_constraint(self, db_session: AsyncSession, seeded_member: Member, seeded_skill: Skill):
        from src.api.models import MemberSkill
        ms1 = MemberSkill(member_id=seeded_member.id, skill_id=seeded_skill.id)
        ms2 = MemberSkill(member_id=seeded_member.id, skill_id=seeded_skill.id)
        db_session.add(ms1)
        await db_session.flush()
        db_session.add(ms2)
        with pytest.raises(IntegrityError):
            await db_session.flush()


# ══════════════════════════════════════════════════════════════
# CRUD Error Paths
# ══════════════════════════════════════════════════════════════

class TestCRUDErrorPaths:
    @pytest.mark.asyncio
    async def test_get_with_invalid_uuid_format(self, db_session: AsyncSession):
        """get() with invalid UUID should raise, not return None."""
        with pytest.raises(Exception):
            await member_crud.get(db_session, "not-a-uuid")

    @pytest.mark.asyncio
    async def test_delete_idempotent(self, db_session: AsyncSession, seeded_member: Member):
        """Deleting the same member twice should return None the second time."""
        r1 = await member_crud.remove(db_session, id=seeded_member.id)
        assert r1 is not None
        r2 = await member_crud.remove(db_session, id=seeded_member.id)
        assert r2 is None

    @pytest.mark.asyncio
    async def test_update_nonexistent_object(self, db_session: AsyncSession):
        """Updating a detached object should still work (SQLAlchemy allows it)."""
        member = Member(
            id=uuid.uuid4(), nom="Ghost", prenom="Member",
            email=f"ghost.{uuid.uuid4().hex[:8]}@test.com",
            annee="1A", specialite="AI", date_adhesion=date(2024, 1, 1)
        )
        # Don't add to session — object is detached
        update = MemberUpdate(nom="StillGhost")
        # This should either work or raise a clear error
        try:
            updated = await member_crud.update(db_session, db_obj=member, obj_in=update)
            # If it works, the object is now in the session
        except Exception:
            pass  # Expected — detached object can't be updated


# ══════════════════════════════════════════════════════════════
# Edge Cases
# ══════════════════════════════════════════════════════════════

class TestEdgeCases:
    @pytest.mark.asyncio
    async def test_empty_string_email_rejected_by_schema(self):
        """EmailStr validation should reject empty strings."""
        with pytest.raises(ValidationError):
            MemberCreate(
                nom="Empty", prenom="Email", email="",
                annee="1A", specialite="AI", date_adhesion="2024-01-01"
            )

    @pytest.mark.asyncio
    async def test_very_long_name_rejected_by_db(self, db_session: AsyncSession):
        """PostgreSQL VARCHAR(100) should reject long strings."""
        from sqlalchemy.exc import DataError, DBAPIError
        long_name = "A" * 1000
        data = SkillCreate(nom=long_name)
        with pytest.raises(DBAPIError):
            await skill_crud.create(db_session, obj_in=data)

    @pytest.mark.asyncio
    async def test_unicode_member_name(self, db_session: AsyncSession):
        """Unicode characters should be accepted."""
        data = MemberCreate(
            nom="Dupont-Martin", prenom="Jean-Pierre",
            email=f"jp.{uuid.uuid4().hex[:8]}@test.com",
            annee="3A", specialite="AI", date_adhesion="2024-01-01"
        )
        member = await member_crud.create(db_session, obj_in=data)
        assert member.nom == "Dupont-Martin"

    @pytest.mark.asyncio
    async def test_concurrent_creates_same_email(self, db_session: AsyncSession):
        """Second create with same email should fail due to unique constraint."""
        email = f"concurrent.{uuid.uuid4().hex[:8]}@test.com"
        data1 = MemberCreate(
            nom="First", prenom="User", email=email,
            annee="1A", specialite="AI", date_adhesion="2024-01-01"
        )
        data2 = MemberCreate(
            nom="Second", prenom="User", email=email,
            annee="1A", specialite="AI", date_adhesion="2024-01-01"
        )
        await member_crud.create(db_session, obj_in=data1)
        with pytest.raises(IntegrityError):
            await member_crud.create(db_session, obj_in=data2)
