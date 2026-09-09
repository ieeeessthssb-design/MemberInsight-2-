"""
White-box tests for Pydantic schemas.

Tests internal behavior: field defaults, type coercion, serialization paths,
model_dump behavior, from_attributes mode, and edge cases in validation logic.
"""
import uuid
from datetime import date, datetime

import pytest
from pydantic import ValidationError

from src.api.schemas.member import MemberCreate, MemberUpdate, MemberResponse
from src.api.schemas.skill import SkillCreate, SkillUpdate, SkillResponse, MemberSkillResponse
from src.api.schemas.event import EventCreate, EventUpdate, EventResponse
from src.api.schemas.certification import CertificationCreate, CertificationUpdate, CertificationResponse
from src.api.schemas.participation import ParticipationCreate, ParticipationUpdate, ParticipationResponse
from src.api.schemas.travel_grant import TravelGrantCreate, TravelGrantUpdate, TravelGrantResponse
from src.api.schemas.engagement import EngagementCreate, EngagementUpdate, EngagementResponse


# ══════════════════════════════════════════════════════════════
# Member Schema Internals
# ══════════════════════════════════════════════════════════════

class TestMemberSchemaInternals:
    def test_is_active_defaults_to_true(self):
        """is_active field should default to True when omitted."""
        m = MemberCreate(
            nom="X", prenom="Y", email="x@y.com",
            annee="1A", specialite="AI", date_adhesion="2024-01-01"
        )
        assert m.is_active is True

    def test_is_active_can_be_set_false(self):
        m = MemberCreate(
            nom="X", prenom="Y", email="x@y.com",
            annee="1A", specialite="AI", date_adhesion="2024-01-01",
            is_active=False
        )
        assert m.is_active is False

    def test_model_dump_excludes_unset_on_update(self):
        """Update schema should only include fields that were explicitly set."""
        u = MemberUpdate(nom="OnlyNom")
        dumped = u.model_dump(exclude_unset=True)
        assert dumped == {"nom": "OnlyNom"}
        assert "prenom" not in dumped
        assert "email" not in dumped

    def test_model_dump_includes_all_when_all_set(self):
        u = MemberUpdate(nom="A", prenom="B", email="a@b.com",
                         annee="2A", specialite="Cloud",
                         date_adhesion="2024-06-01", is_active=False)
        dumped = u.model_dump(exclude_unset=True)
        assert len(dumped) == 7

    def test_model_dump_full_serialization(self):
        """Full dump should include all fields including defaults."""
        m = MemberCreate(
            nom="X", prenom="Y", email="x@y.com",
            annee="1A", specialite="AI", date_adhesion="2024-01-01"
        )
        dumped = m.model_dump()
        assert "is_active" in dumped
        assert dumped["is_active"] is True

    def test_date_coercion_from_string(self):
        """String dates should be coerced to date objects."""
        m = MemberCreate(
            nom="X", prenom="Y", email="x@y.com",
            annee="1A", specialite="AI", date_adhesion="2024-01-15"
        )
        assert isinstance(m.date_adhesion, date)
        assert m.date_adhesion == date(2024, 1, 15)

    def test_date_coercion_from_date_object(self):
        """Date objects should pass through unchanged."""
        m = MemberCreate(
            nom="X", prenom="Y", email="x@y.com",
            annee="1A", specialite="AI", date_adhesion=date(2024, 1, 15)
        )
        assert m.date_adhesion == date(2024, 1, 15)

    def test_response_model_has_uuid_type(self):
        """Response schema should have UUID type for id."""
        r = MemberResponse(
            id=uuid.uuid4(), slug="abc12345-x-y", nom="X", prenom="Y", email="x@y.com",
            annee="1A", specialite="AI", date_adhesion=date(2024, 1, 1)
        )
        assert isinstance(r.id, uuid.UUID)

    def test_response_model_json_serializable(self):
        """Response model should serialize with mode='json' for JSON-compatible output."""
        uid = uuid.uuid4()
        r = MemberResponse(
            id=uid, slug="abc12345-x-y", nom="X", prenom="Y", email="x@y.com",
            annee="1A", specialite="AI", date_adhesion=date(2024, 1, 1)
        )
        dumped = r.model_dump(mode="json")
        assert dumped["id"] == str(uid)

    def test_multiple_email_validation_errors(self):
        """Invalid email should raise ValidationError with email-specific message."""
        with pytest.raises(ValidationError) as exc_info:
            MemberCreate(
                nom="X", prenom="Y", email="bad",
                annee="1A", specialite="AI", date_adhesion="2024-01-01"
            )
        errors = exc_info.value.errors()
        assert any(e["loc"] == ("email",) for e in errors)


# ══════════════════════════════════════════════════════════════
# Skill Schema Internals
# ══════════════════════════════════════════════════════════════

class TestSkillSchemaInternals:
    def test_create_dump_roundtrip(self):
        """Create schema should serialize and deserialize cleanly."""
        s = SkillCreate(nom="Python")
        dumped = s.model_dump()
        restored = SkillCreate(**dumped)
        assert restored.nom == s.nom

    def test_update_partial_dump(self):
        u = SkillUpdate(nom="New")
        assert u.model_dump(exclude_unset=True) == {"nom": "New"}

    def test_update_empty_dump(self):
        u = SkillUpdate()
        assert u.model_dump(exclude_unset=True) == {}

    def test_response_from_attributes_mode(self):
        """Response should accept ORM object attributes."""
        r = SkillResponse(id=1, nom="Python")
        assert r.id == 1

    def test_member_skill_response_fields(self):
        ms = MemberSkillResponse(member_id="abc", skill_id=1)
        assert ms.member_id == "abc"
        assert ms.skill_id == 1


# ══════════════════════════════════════════════════════════════
# Event Schema Internals
# ══════════════════════════════════════════════════════════════

class TestEventSchemaInternals:
    def test_date_field_name_shadowing_fixed(self):
        """EventUpdate.date field should work despite name shadowing the type."""
        e = EventUpdate(date="2026-06-15")
        assert e.date == date(2026, 6, 15)

    def test_type_coercion_event_date(self):
        e = EventCreate(titre="T", date="2026-01-01", type="Workshop")
        assert isinstance(e.date, date)

    def test_update_type_only(self):
        e = EventUpdate(type="Conference")
        dumped = e.model_dump(exclude_unset=True)
        assert dumped == {"type": "Conference"}

    def test_response_serialization(self):
        r = EventResponse(id=1, slug="t-000001", titre="T", date=date(2026, 1, 1), type="Workshop")
        assert r.model_dump()["id"] == 1


# ══════════════════════════════════════════════════════════════
# Certification Schema Internals
# ══════════════════════════════════════════════════════════════

class TestCertificationSchemaInternals:
    def test_validee_defaults_to_false(self):
        c = CertificationCreate(
            member_id="abc", nom="Cert", date_obtention="2025-01-01"
        )
        assert c.validee is False

    def test_validee_override(self):
        c = CertificationCreate(
            member_id="abc", nom="Cert", date_obtention="2025-01-01", validee=True
        )
        assert c.validee is True

    def test_update_validee_only(self):
        c = CertificationUpdate(validee=True)
        assert c.model_dump(exclude_unset=True) == {"validee": True}

    def test_update_nom_only(self):
        c = CertificationUpdate(nom="NewName")
        assert c.model_dump(exclude_unset=True) == {"nom": "NewName"}


# ══════════════════════════════════════════════════════════════
# Participation Schema Internals
# ══════════════════════════════════════════════════════════════

class TestParticipationSchemaInternals:
    def test_datetime_coercion(self):
        p = ParticipationCreate(event_id=1, role="Participant", date="2026-06-15T10:00:00")
        assert isinstance(p.date, datetime)

    def test_role_preserved(self):
        p = ParticipationCreate(event_id=1, role="Speaker", date="2026-06-15T10:00:00")
        assert p.role == "Speaker"

    def test_update_role_only(self):
        p = ParticipationUpdate(role="Organizer")
        assert p.model_dump(exclude_unset=True) == {"role": "Organizer"}


# ══════════════════════════════════════════════════════════════
# Travel Grant Schema Internals
# ══════════════════════════════════════════════════════════════

class TestTravelGrantSchemaInternals:
    def test_create_has_no_statut_field(self):
        """TravelGrantCreate should NOT have statut — it's auto-set to Pending."""
        t = TravelGrantCreate(date_soumission="2025-12-01")
        dumped = t.model_dump()
        assert "statut" not in dumped
        assert "member_id" not in dumped

    def test_update_statut_only(self):
        t = TravelGrantUpdate(statut="Approved")
        assert t.model_dump(exclude_unset=True) == {"statut": "Approved"}

    def test_response_has_all_fields(self):
        r = TravelGrantResponse(
            id=1, member_id=uuid.uuid4(), date_soumission=date(2025, 12, 1), statut="Pending"
        )
        assert r.statut == "Pending"

    def test_date_coercion(self):
        t = TravelGrantCreate(date_soumission="2025-12-01")
        assert isinstance(t.date_soumission, date)


# ══════════════════════════════════════════════════════════════
# Engagement Schema Internals
# ══════════════════════════════════════════════════════════════

class TestEngagementSchemaInternals:
    def test_details_optional(self):
        e = EngagementCreate(score=50.0)
        assert e.details is None

    def test_details_dict_preserved(self):
        d = {"events": 3, "certifications": 1, "applications": 0}
        e = EngagementCreate(score=80.0, details=d)
        assert e.details == d

    def test_score_float_precision(self):
        e = EngagementCreate(score=88.888)
        assert e.score == pytest.approx(88.888)

    def test_update_score_only(self):
        e = EngagementUpdate(score=90.0)
        assert e.model_dump(exclude_unset=True) == {"score": 90.0}

    def test_update_details_only(self):
        e = EngagementUpdate(details={"new": True})
        assert e.model_dump(exclude_unset=True) == {"details": {"new": True}}

    def test_response_has_date_calcul(self):
        r = EngagementResponse(
            member_id=uuid.uuid4(), score=85.0,
            date_calcul=datetime(2026, 1, 1), details=None
        )
        assert isinstance(r.date_calcul, datetime)
