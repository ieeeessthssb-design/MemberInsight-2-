"""
White-box tests for CRUD layer internals.

Tests internal code paths: base class generic behavior, None handling,
empty result sets, flush vs commit semantics, relationship loading,
and edge cases in entity-specific CRUD methods.
"""
import uuid
from datetime import date, datetime

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud.base import CRUDBase
from src.api.crud.member import member_crud
from src.api.crud.skill import skill_crud
from src.api.crud.event import event_crud
from src.api.crud.certification import certification_crud
from src.api.crud.participation import participation_crud
from src.api.crud.travel_grant import travel_grant_crud
from src.api.crud.engagement import engagement_crud
from src.api.models import Member, Skill, Event
from src.api.schemas.member import MemberCreate, MemberUpdate
from src.api.schemas.skill import SkillCreate, SkillUpdate
from src.api.schemas.engagement import EngagementCreate


# ══════════════════════════════════════════════════════════════
# Base CRUD Class Internals
# ══════════════════════════════════════════════════════════════

class TestCRUDBaseInternals:
    def test_base_class_is_generic(self):
        """CRUDBase should be parameterized with model types."""
        assert hasattr(CRUDBase, 'get')
        assert hasattr(CRUDBase, 'get_multi')
        assert hasattr(CRUDBase, 'create')
        assert hasattr(CRUDBase, 'update')
        assert hasattr(CRUDBase, 'remove')
        assert hasattr(CRUDBase, 'count')

    def test_base_class_init_stores_model(self):
        """CRUDBase.__init__ should store the model class."""
        crud = CRUDBase(Member)
        assert crud.model is Member

    @pytest.mark.asyncio
    async def test_get_returns_none_for_missing(self, db_session: AsyncSession):
        """get() should return None when ID doesn't exist, not raise."""
        result = await member_crud.get(db_session, uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_get_multi_empty_table(self, db_session: AsyncSession):
        """get_multi() on empty table should return empty list."""
        result = await member_crud.get_multi(db_session, skip=0, limit=10)
        assert result == []

    @pytest.mark.asyncio
    async def test_count_empty_table(self, db_session: AsyncSession):
        """count() on empty table should return 0."""
        count = await member_crud.count(db_session)
        assert count == 0

    @pytest.mark.asyncio
    async def test_remove_nonexistent_returns_none(self, db_session: AsyncSession):
        """remove() on non-existent ID should return None."""
        result = await member_crud.remove(db_session, id=uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_create_returns_flushed_object(self, db_session: AsyncSession):
        """create() should return object with generated ID after flush."""
        data = MemberCreate(
            nom="Flush", prenom="Test", email=f"flush.{uuid.uuid4().hex[:8]}@test.com",
            annee="1A", specialite="AI", date_adhesion="2024-01-01"
        )
        member = await member_crud.create(db_session, obj_in=data)
        assert member.id is not None
        assert isinstance(member.id, uuid.UUID)

    @pytest.mark.asyncio
    async def test_update_only_modifies_set_fields(self, db_session: AsyncSession):
        """update() should only change fields present in the update schema."""
        data = MemberCreate(
            nom="Original", prenom="Keep", email=f"orig.{uuid.uuid4().hex[:8]}@test.com",
            annee="1A", specialite="AI", date_adhesion="2024-01-01"
        )
        member = await member_crud.create(db_session, obj_in=data)
        original_email = member.email

        update = MemberUpdate(nom="Changed")
        updated = await member_crud.update(db_session, db_obj=member, obj_in=update)

        assert updated.nom == "Changed"
        assert updated.email == original_email  # unchanged

    @pytest.mark.asyncio
    async def test_update_empty_update_no_change(self, db_session: AsyncSession):
        """Empty update should not modify any fields."""
        data = MemberCreate(
            nom="Stable", prenom="NoChange", email=f"stable.{uuid.uuid4().hex[:8]}@test.com",
            annee="1A", specialite="AI", date_adhesion="2024-01-01"
        )
        member = await member_crud.create(db_session, obj_in=data)
        original_nom = member.nom

        update = MemberUpdate()
        updated = await member_crud.update(db_session, db_obj=member, obj_in=update)

        assert updated.nom == original_nom

    @pytest.mark.asyncio
    async def test_get_multi_pagination_boundary(self, db_session: AsyncSession):
        """Pagination with skip >= total should return empty list."""
        data = MemberCreate(
            nom="Single", prenom="Test", email=f"single.{uuid.uuid4().hex[:8]}@test.com",
            annee="1A", specialite="AI", date_adhesion="2024-01-01"
        )
        await member_crud.create(db_session, obj_in=data)

        result = await member_crud.get_multi(db_session, skip=100, limit=10)
        assert result == []

    @pytest.mark.asyncio
    async def test_get_multi_limit_zero(self, db_session: AsyncSession):
        """Limit of 0 should return empty list."""
        result = await member_crud.get_multi(db_session, skip=0, limit=0)
        assert result == []


# ══════════════════════════════════════════════════════════════
# Member CRUD Internals
# ══════════════════════════════════════════════════════════════

class TestMemberCRUDInternals:
    @pytest.mark.asyncio
    async def test_get_loads_relationships(self, db_session: AsyncSession, seeded_member: Member):
        """get() should eagerly load skills, certifications, scores."""
        fetched = await member_crud.get(db_session, seeded_member.id)
        assert hasattr(fetched, 'skills')
        assert hasattr(fetched, 'certifications')
        assert hasattr(fetched, 'engagement_scores')
        assert isinstance(fetched.skills, list)
        assert isinstance(fetched.certifications, list)

    @pytest.mark.asyncio
    async def test_get_by_email_returns_none_for_missing(self, db_session: AsyncSession):
        result = await member_crud.get_by_email(db_session, email="nonexistent@test.com")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_active_filters_inactive(self, db_session: AsyncSession):
        """get_active should exclude inactive members."""
        active = Member(
            id=uuid.uuid4(), nom="Active", prenom="Test",
            email=f"active.{uuid.uuid4().hex[:8]}@test.com",
            annee="1A", specialite="AI", date_adhesion=date(2024, 1, 1),
            is_active=True
        )
        inactive = Member(
            id=uuid.uuid4(), nom="Inactive", prenom="Test",
            email=f"inactive.{uuid.uuid4().hex[:8]}@test.com",
            annee="1A", specialite="AI", date_adhesion=date(2024, 1, 1),
            is_active=False
        )
        db_session.add_all([active, inactive])
        await db_session.flush()

        result = await member_crud.get_active(db_session, skip=0, limit=100)
        active_emails = [m.email for m in result]
        assert active.email in active_emails
        assert inactive.email not in active_emails

    @pytest.mark.asyncio
    async def test_get_member_skills_empty(self, db_session: AsyncSession, seeded_member: Member):
        result = await member_crud.get_member_skills(db_session, seeded_member.id)
        assert result == []

    @pytest.mark.asyncio
    async def test_get_member_certifications_empty(self, db_session: AsyncSession, seeded_member: Member):
        result = await member_crud.get_member_certifications(db_session, seeded_member.id)
        assert result == []

    @pytest.mark.asyncio
    async def test_get_member_scores_empty(self, db_session: AsyncSession, seeded_member: Member):
        result = await member_crud.get_member_scores(db_session, seeded_member.id)
        assert result == []


# ══════════════════════════════════════════════════════════════
# Skill CRUD Internals
# ══════════════════════════════════════════════════════════════

class TestSkillCRUDInternals:
    @pytest.mark.asyncio
    async def test_get_by_name_none(self, db_session: AsyncSession):
        result = await skill_crud.get_by_name(db_session, name="NonexistentSkill")
        assert result is None

    @pytest.mark.asyncio
    async def test_add_member_skill_returns_association(self, db_session: AsyncSession, seeded_member: Member, seeded_skill: Skill):
        ms = await skill_crud.add_member_skill(
            db_session, member_id=str(seeded_member.id), skill_id=seeded_skill.id
        )
        assert hasattr(ms, 'member_id')
        assert hasattr(ms, 'skill_id')

    @pytest.mark.asyncio
    async def test_remove_member_skill_idempotent(self, db_session: AsyncSession):
        """Removing a non-existent association should not raise."""
        r1 = await skill_crud.remove_member_skill(db_session, member_id=str(uuid.uuid4()), skill_id=99999)
        r2 = await skill_crud.remove_member_skill(db_session, member_id=str(uuid.uuid4()), skill_id=99999)
        assert r1 is False
        assert r2 is False


# ══════════════════════════════════════════════════════════════
# Event CRUD Internals
# ══════════════════════════════════════════════════════════════

class TestEventCRUDInternals:
    @pytest.mark.asyncio
    async def test_get_loads_participations(self, db_session: AsyncSession, seeded_event: Event):
        fetched = await event_crud.get(db_session, seeded_event.id)
        assert hasattr(fetched, 'participations')
        assert isinstance(fetched.participations, list)

    @pytest.mark.asyncio
    async def test_get_by_type_empty(self, db_session: AsyncSession):
        result = await event_crud.get_by_type(db_session, event_type="NonexistentType")
        assert result == []

    @pytest.mark.asyncio
    async def test_get_participants_empty(self, db_session: AsyncSession, seeded_event: Event):
        result = await event_crud.get_participants(db_session, seeded_event.id)
        assert result == []


# ══════════════════════════════════════════════════════════════
# Certification CRUD Internals
# ══════════════════════════════════════════════════════════════

class TestCertificationCRUDInternals:
    @pytest.mark.asyncio
    async def test_get_by_member_empty(self, db_session: AsyncSession, seeded_member: Member):
        result = await certification_crud.get_by_member(db_session, member_id=str(seeded_member.id))
        assert result == []

    @pytest.mark.asyncio
    async def test_get_validated_empty(self, db_session: AsyncSession):
        result = await certification_crud.get_validated(db_session)
        assert result == []


# ══════════════════════════════════════════════════════════════
# Participation CRUD Internals
# ══════════════════════════════════════════════════════════════

class TestParticipationCRUDInternals:
    @pytest.mark.asyncio
    async def test_get_composite_key_none(self, db_session: AsyncSession, seeded_event: Event):
        result = await participation_crud.get(db_session, (str(uuid.uuid4()), seeded_event.id))
        assert result is None

    @pytest.mark.asyncio
    async def test_get_by_member_empty(self, db_session: AsyncSession, seeded_member: Member):
        result = await participation_crud.get_by_member(db_session, member_id=str(seeded_member.id))
        assert result == []

    @pytest.mark.asyncio
    async def test_get_by_event_empty(self, db_session: AsyncSession, seeded_event: Event):
        result = await participation_crud.get_by_event(db_session, event_id=seeded_event.id)
        assert result == []

    @pytest.mark.asyncio
    async def test_remove_nonexistent_returns_none(self, db_session: AsyncSession, seeded_event: Event):
        result = await participation_crud.remove(
            db_session, member_id=str(uuid.uuid4()), event_id=seeded_event.id
        )
        assert result is None


# ══════════════════════════════════════════════════════════════
# Travel Grant CRUD Internals
# ══════════════════════════════════════════════════════════════

class TestTravelGrantCRUDInternals:
    @pytest.mark.asyncio
    async def test_create_sets_status_pending(self, db_session: AsyncSession, seeded_member: Member):
        """create() should auto-set statut to 'Pending'."""
        from src.api.schemas.travel_grant import TravelGrantCreate
        data = TravelGrantCreate(date_soumission=date(2025, 12, 1))
        grant = await travel_grant_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        assert grant.statut == "Pending"

    @pytest.mark.asyncio
    async def test_get_by_status_empty(self, db_session: AsyncSession):
        result = await travel_grant_crud.get_by_status(db_session, status="Nonexistent")
        assert result == []

    @pytest.mark.asyncio
    async def test_get_by_member_empty(self, db_session: AsyncSession, seeded_member: Member):
        result = await travel_grant_crud.get_by_member(db_session, member_id=str(seeded_member.id))
        assert result == []


# ══════════════════════════════════════════════════════════════
# Engagement CRUD Internals
# ══════════════════════════════════════════════════════════════

class TestEngagementCRUDInternals:
    @pytest.mark.asyncio
    async def test_get_by_member_none(self, db_session: AsyncSession, seeded_member: Member):
        result = await engagement_crud.get_by_member(db_session, member_id=str(seeded_member.id))
        assert result is None

    @pytest.mark.asyncio
    async def test_create_sets_timestamp(self, db_session: AsyncSession, seeded_member: Member):
        """create() should auto-set date_calcul to current time."""
        data = EngagementCreate(score=80.0)
        score = await engagement_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        assert score.date_calcul is not None
        assert isinstance(score.date_calcul, datetime)

    @pytest.mark.asyncio
    async def test_create_with_details(self, db_session: AsyncSession, seeded_member: Member):
        """create() should preserve details dict."""
        details = {"events": 5, "certifications": 2, "applications": 1}
        data = EngagementCreate(score=90.0, details=details)
        score = await engagement_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        assert score.details == details

    @pytest.mark.asyncio
    async def test_create_without_details(self, db_session: AsyncSession, seeded_member: Member):
        data = EngagementCreate(score=50.0)
        score = await engagement_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        assert score.details is None
