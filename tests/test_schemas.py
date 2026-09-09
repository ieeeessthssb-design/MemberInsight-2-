"""
Unit tests for Pydantic schemas.

Tests validation rules, default values, and error handling
for all Create/Update/Response schemas.
"""
import uuid
from datetime import date, datetime

import pytest
from pydantic import ValidationError

from src.api.schemas.member import MemberCreate, MemberUpdate, MemberResponse
from src.api.schemas.skill import SkillCreate, SkillUpdate, SkillResponse
from src.api.schemas.event import EventCreate, EventUpdate, EventResponse
from src.api.schemas.certification import CertificationCreate, CertificationUpdate, CertificationResponse
from src.api.schemas.participation import ParticipationCreate, ParticipationUpdate, ParticipationResponse
from src.api.schemas.travel_grant import TravelGrantCreate, TravelGrantUpdate, TravelGrantResponse
from src.api.schemas.engagement import EngagementCreate, EngagementUpdate, EngagementResponse


# ══════════════════════════════════════════════════════════════
# Member Schemas
# ══════════════════════════════════════════════════════════════

class TestMemberCreate:
    def test_valid_member(self):
        m = MemberCreate(
            nom="Dupont", prenom="Jean", email="jean@test.com",
            annee="3A", specialite="AI", date_adhesion="2024-01-15"
        )
        assert m.nom == "Dupont"
        assert m.is_active is True  # default

    def test_invalid_email_rejected(self):
        with pytest.raises(ValidationError):
            MemberCreate(
                nom="Dupont", prenom="Jean", email="not-an-email",
                annee="3A", specialite="AI", date_adhesion="2024-01-15"
            )

    def test_missing_required_field(self):
        with pytest.raises(ValidationError):
            MemberCreate(nom="Dupont")  # missing prenom, email, etc.


class TestMemberUpdate:
    def test_partial_update(self):
        m = MemberUpdate(nom="Martin")
        data = m.model_dump(exclude_unset=True)
        assert data == {"nom": "Martin"}

    def test_empty_update(self):
        m = MemberUpdate()
        data = m.model_dump(exclude_unset=True)
        assert data == {}

    def test_all_fields_optional(self):
        m = MemberUpdate(nom="X", prenom="Y", email="x@y.com", annee="1A", specialite="Cloud", date_adhesion="2024-01-01", is_active=False)
        assert m.nom == "X"
        assert m.is_active is False


class TestMemberResponse:
    def test_from_attributes(self):
        m = MemberResponse(
            id=uuid.uuid4(), slug="abc12345-jean-dupont", nom="Dupont", prenom="Jean",
            email="jean@test.com", annee="3A", specialite="AI",
            date_adhesion=date(2024, 1, 15), is_active=True
        )
        assert isinstance(m.id, uuid.UUID)


# ══════════════════════════════════════════════════════════════
# Skill Schemas
# ══════════════════════════════════════════════════════════════

class TestSkillCreate:
    def test_valid(self):
        s = SkillCreate(nom="Python")
        assert s.nom == "Python"

    def test_empty_name_accepted(self):
        # Pydantic accepts empty strings by default; add min_length to schema if needed
        s = SkillCreate(nom="")
        assert s.nom == ""


class TestSkillUpdate:
    def test_partial(self):
        s = SkillUpdate(nom="Java")
        assert s.model_dump(exclude_unset=True) == {"nom": "Java"}


# ══════════════════════════════════════════════════════════════
# Event Schemas
# ══════════════════════════════════════════════════════════════

class TestEventCreate:
    def test_valid(self):
        e = EventCreate(titre="Hackathon 2026", date="2026-06-15", type="Hackathon")
        assert e.titre == "Hackathon 2026"
        assert e.type == "Hackathon"

    def test_invalid_date_format(self):
        with pytest.raises(ValidationError):
            EventCreate(titre="Test", date="not-a-date", type="Workshop")


class TestEventUpdate:
    def test_partial(self):
        e = EventUpdate(type="Conference")
        assert e.model_dump(exclude_unset=True) == {"type": "Conference"}


# ══════════════════════════════════════════════════════════════
# Certification Schemas
# ══════════════════════════════════════════════════════════════

class TestCertificationCreate:
    def test_valid(self):
        c = CertificationCreate(
            member_id=str(uuid.uuid4()), nom="Python Cert",
            date_obtention="2025-03-10", validee=True
        )
        assert c.validee is True

    def test_default_validee_is_false(self):
        c = CertificationCreate(
            member_id=str(uuid.uuid4()), nom="Java Cert",
            date_obtention="2025-01-01"
        )
        assert c.validee is False


class TestCertificationUpdate:
    def test_partial(self):
        c = CertificationUpdate(validee=True)
        assert c.model_dump(exclude_unset=True) == {"validee": True}


# ══════════════════════════════════════════════════════════════
# Participation Schemas
# ══════════════════════════════════════════════════════════════

class TestParticipationCreate:
    def test_valid(self):
        p = ParticipationCreate(event_id=1, role="Participant", date="2026-06-15T10:00:00")
        assert p.event_id == 1
        assert p.role == "Participant"


# ══════════════════════════════════════════════════════════════
# Travel Grant Schemas
# ══════════════════════════════════════════════════════════════

class TestTravelGrantCreate:
    def test_valid(self):
        t = TravelGrantCreate(date_soumission="2025-12-01")
        assert t.date_soumission == date(2025, 12, 1)


class TestTravelGrantUpdate:
    def test_status_change(self):
        t = TravelGrantUpdate(statut="Approved")
        assert t.statut == "Approved"


# ══════════════════════════════════════════════════════════════
# Engagement Schemas
# ══════════════════════════════════════════════════════════════

class TestEngagementCreate:
    def test_valid(self):
        e = EngagementCreate(score=85.5, details={"events": 5})
        assert e.score == 85.5
        assert e.details == {"events": 5}

    def test_without_details(self):
        e = EngagementCreate(score=50.0)
        assert e.details is None


class TestEngagementUpdate:
    def test_partial(self):
        e = EngagementUpdate(score=90.0)
        assert e.model_dump(exclude_unset=True) == {"score": 90.0}
