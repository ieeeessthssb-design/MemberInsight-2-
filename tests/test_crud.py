"""
Integration tests for CRUD operations.

Tests the full CRUD lifecycle against the real PostgreSQL database.
"""
import uuid
from datetime import date, datetime

import pytest
import pytest_asyncio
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
from src.api.schemas.skill import SkillCreate, SkillUpdate
from src.api.schemas.event import EventCreate, EventUpdate
from src.api.schemas.certification import CertificationCreate, CertificationUpdate
from src.api.schemas.participation import ParticipationCreate
from src.api.schemas.travel_grant import TravelGrantCreate, TravelGrantUpdate
from src.api.schemas.engagement import EngagementCreate, EngagementUpdate


# ══════════════════════════════════════════════════════════════
# Member CRUD
# ══════════════════════════════════════════════════════════════

class TestMemberCRUD:
    @pytest.mark.asyncio
    async def test_create_member(self, db_session: AsyncSession):
        data = MemberCreate(
            nom="TestCRUD", prenom="User", email=f"crud.{uuid.uuid4().hex[:8]}@test.com",
            annee="2A", specialite="AI", date_adhesion="2024-06-01"
        )
        member = await member_crud.create(db_session, obj_in=data)
        assert member.id is not None
        assert member.nom == "TestCRUD"

    @pytest.mark.asyncio
    async def test_get_member(self, db_session: AsyncSession, seeded_member: Member):
        fetched = await member_crud.get(db_session, seeded_member.id)
        assert fetched is not None
        assert fetched.id == seeded_member.id
        assert fetched.nom == "TestUser"

    @pytest.mark.asyncio
    async def test_get_nonexistent_returns_none(self, db_session: AsyncSession):
        result = await member_crud.get(db_session, uuid.uuid4())
        assert result is None

    @pytest.mark.asyncio
    async def test_get_by_email(self, db_session: AsyncSession, seeded_member: Member):
        fetched = await member_crud.get_by_email(db_session, email=seeded_member.email)
        assert fetched is not None
        assert fetched.id == seeded_member.id

    @pytest.mark.asyncio
    async def test_update_member(self, db_session: AsyncSession, seeded_member: Member):
        update = MemberUpdate(nom="UpdatedName")
        updated = await member_crud.update(db_session, db_obj=seeded_member, obj_in=update)
        assert updated.nom == "UpdatedName"
        assert updated.prenom == "TestPrenom"

    @pytest.mark.asyncio
    async def test_delete_member(self, db_session: AsyncSession, seeded_member: Member):
        deleted = await member_crud.remove(db_session, id=seeded_member.id)
        assert deleted is not None
        fetched = await member_crud.get(db_session, seeded_member.id)
        assert fetched is None

    @pytest.mark.asyncio
    async def test_get_multi(self, db_session: AsyncSession):
        for i in range(3):
            data = MemberCreate(
                nom=f"Multi{i}", prenom="Test", email=f"multi{i}.{uuid.uuid4().hex[:6]}@test.com",
                annee="1A", specialite="Cloud", date_adhesion="2024-01-01"
            )
            await member_crud.create(db_session, obj_in=data)

        all_members = await member_crud.get_multi(db_session, skip=0, limit=100)
        assert len(all_members) >= 3

    @pytest.mark.asyncio
    async def test_count(self, db_session: AsyncSession, seeded_member: Member):
        count = await member_crud.count(db_session)
        assert count >= 1


# ══════════════════════════════════════════════════════════════
# Skill CRUD
# ══════════════════════════════════════════════════════════════

class TestSkillCRUD:
    @pytest.mark.asyncio
    async def test_create_skill(self, db_session: AsyncSession):
        data = SkillCreate(nom=f"Skill_{uuid.uuid4().hex[:6]}")
        skill = await skill_crud.create(db_session, obj_in=data)
        assert skill.id is not None

    @pytest.mark.asyncio
    async def test_get_by_name(self, db_session: AsyncSession, seeded_skill: Skill):
        fetched = await skill_crud.get_by_name(db_session, name=seeded_skill.nom)
        assert fetched is not None

    @pytest.mark.asyncio
    async def test_update_skill(self, db_session: AsyncSession, seeded_skill: Skill):
        update = SkillUpdate(nom="UpdatedSkill")
        updated = await skill_crud.update(db_session, db_obj=seeded_skill, obj_in=update)
        assert updated.nom == "UpdatedSkill"

    @pytest.mark.asyncio
    async def test_add_member_skill(self, db_session: AsyncSession, seeded_member: Member, seeded_skill: Skill):
        ms = await skill_crud.add_member_skill(
            db_session, member_id=str(seeded_member.id), skill_id=seeded_skill.id
        )
        assert str(ms.member_id) == str(seeded_member.id)

    @pytest.mark.asyncio
    async def test_remove_member_skill(self, db_session: AsyncSession, seeded_member: Member, seeded_skill: Skill):
        await skill_crud.add_member_skill(
            db_session, member_id=str(seeded_member.id), skill_id=seeded_skill.id
        )
        removed = await skill_crud.remove_member_skill(
            db_session, member_id=str(seeded_member.id), skill_id=seeded_skill.id
        )
        assert removed is True

    @pytest.mark.asyncio
    async def test_remove_nonexistent_association(self, db_session: AsyncSession):
        removed = await skill_crud.remove_member_skill(
            db_session, member_id=str(uuid.uuid4()), skill_id=99999
        )
        assert removed is False


# ══════════════════════════════════════════════════════════════
# Event CRUD
# ══════════════════════════════════════════════════════════════

class TestEventCRUD:
    @pytest.mark.asyncio
    async def test_create_event(self, db_session: AsyncSession):
        data = EventCreate(titre="Test Event", date="2026-08-01", type="Workshop")
        event = await event_crud.create(db_session, obj_in=data)
        assert event.id is not None

    @pytest.mark.asyncio
    async def test_get_event(self, db_session: AsyncSession, seeded_event: Event):
        fetched = await event_crud.get(db_session, seeded_event.id)
        assert fetched is not None

    @pytest.mark.asyncio
    async def test_get_by_type(self, db_session: AsyncSession, seeded_event: Event):
        events = await event_crud.get_by_type(db_session, event_type="Workshop")
        assert len(events) >= 1

    @pytest.mark.asyncio
    async def test_update_event(self, db_session: AsyncSession, seeded_event: Event):
        update = EventUpdate(titre="Updated Event")
        updated = await event_crud.update(db_session, db_obj=seeded_event, obj_in=update)
        assert updated.titre == "Updated Event"


# ══════════════════════════════════════════════════════════════
# Certification CRUD
# ══════════════════════════════════════════════════════════════

class TestCertificationCRUD:
    @pytest.mark.asyncio
    async def test_create_certification(self, db_session: AsyncSession, seeded_member: Member):
        data = CertificationCreate(
            member_id=str(seeded_member.id), nom="PyTest Cert",
            date_obtention="2025-06-01", validee=True
        )
        cert = await certification_crud.create(db_session, obj_in=data)
        assert cert.id is not None

    @pytest.mark.asyncio
    async def test_get_by_member(self, db_session: AsyncSession, seeded_member: Member):
        data = CertificationCreate(
            member_id=str(seeded_member.id), nom="Member Cert",
            date_obtention="2025-06-01"
        )
        await certification_crud.create(db_session, obj_in=data)
        certs = await certification_crud.get_by_member(db_session, member_id=str(seeded_member.id))
        assert len(certs) >= 1

    @pytest.mark.asyncio
    async def test_update_validee(self, db_session: AsyncSession, seeded_member: Member):
        data = CertificationCreate(
            member_id=str(seeded_member.id), nom="Update Cert",
            date_obtention="2025-06-01", validee=False
        )
        cert = await certification_crud.create(db_session, obj_in=data)
        update = CertificationUpdate(validee=True)
        updated = await certification_crud.update(db_session, db_obj=cert, obj_in=update)
        assert updated.validee is True


# ══════════════════════════════════════════════════════════════
# Participation CRUD
# ══════════════════════════════════════════════════════════════

class TestParticipationCRUD:
    @pytest.mark.asyncio
    async def test_create_participation(self, db_session: AsyncSession, seeded_member: Member, seeded_event: Event):
        data = ParticipationCreate(
            event_id=seeded_event.id, role="Participant",
            date=datetime(2026, 7, 1, 10, 0, 0)
        )
        part = await participation_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        assert part.member_id == seeded_member.id

    @pytest.mark.asyncio
    async def test_get_by_member(self, db_session: AsyncSession, seeded_member: Member, seeded_event: Event):
        data = ParticipationCreate(
            event_id=seeded_event.id, role="Volunteer",
            date=datetime(2026, 7, 1, 10, 0, 0)
        )
        await participation_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        parts = await participation_crud.get_by_member(db_session, member_id=str(seeded_member.id))
        assert len(parts) >= 1

    @pytest.mark.asyncio
    async def test_remove_participation(self, db_session: AsyncSession, seeded_member: Member, seeded_event: Event):
        data = ParticipationCreate(
            event_id=seeded_event.id, role="Speaker",
            date=datetime(2026, 7, 1, 10, 0, 0)
        )
        await participation_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        removed = await participation_crud.remove(
            db_session, member_id=str(seeded_member.id), event_id=seeded_event.id
        )
        assert removed is not None


# ══════════════════════════════════════════════════════════════
# Travel Grant CRUD
# ══════════════════════════════════════════════════════════════

class TestTravelGrantCRUD:
    @pytest.mark.asyncio
    async def test_create_grant(self, db_session: AsyncSession, seeded_member: Member):
        data = TravelGrantCreate(date_soumission=date(2025, 12, 1))
        grant = await travel_grant_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        assert grant.statut == "Pending"

    @pytest.mark.asyncio
    async def test_update_status(self, db_session: AsyncSession, seeded_member: Member):
        data = TravelGrantCreate(date_soumission=date(2025, 12, 1))
        grant = await travel_grant_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        update = TravelGrantUpdate(statut="Approved")
        updated = await travel_grant_crud.update(db_session, db_obj=grant, obj_in=update)
        assert updated.statut == "Approved"

    @pytest.mark.asyncio
    async def test_get_by_status(self, db_session: AsyncSession, seeded_member: Member):
        data = TravelGrantCreate(date_soumission=date(2025, 12, 1))
        await travel_grant_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        pending = await travel_grant_crud.get_by_status(db_session, status="Pending")
        assert len(pending) >= 1


# ══════════════════════════════════════════════════════════════
# Engagement CRUD
# ══════════════════════════════════════════════════════════════

class TestEngagementCRUD:
    @pytest.mark.asyncio
    async def test_create_score(self, db_session: AsyncSession, seeded_member: Member):
        data = EngagementCreate(score=88.5, details={"events": 3})
        score = await engagement_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        assert score.score == 88.5

    @pytest.mark.asyncio
    async def test_get_by_member(self, db_session: AsyncSession, seeded_member: Member):
        data = EngagementCreate(score=75.0)
        await engagement_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        latest = await engagement_crud.get_by_member(db_session, member_id=str(seeded_member.id))
        assert latest is not None

    @pytest.mark.asyncio
    async def test_update_score(self, db_session: AsyncSession, seeded_member: Member):
        data = EngagementCreate(score=60.0)
        score = await engagement_crud.create(
            db_session, member_id=str(seeded_member.id), obj_in=data
        )
        update = EngagementUpdate(score=95.0)
        updated = await engagement_crud.update(db_session, db_obj=score, obj_in=update)
        assert updated.score == 95.0
