"""
API integration tests — full HTTP request/response cycle for all endpoints.

Uses httpx.AsyncClient with ASGI transport to test FastAPI routes
against a real PostgreSQL database.
"""
import uuid
from datetime import date

import pytest

from src.api.models import Member


# ─── Health ────────────────────────────────────────────────────────────────────

class TestHealth:
    async def test_health_returns_ok(self, auth_client):
        resp = await auth_client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert "version" in data


# ─── Members ───────────────────────────────────────────────────────────────────

class TestMembersAPI:
    BASE = "/api/v1/members"

    def _member_payload(self, **overrides):
        return {
            "nom": "Dupont",
            "prenom": "Jean",
            "email": f"jean.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "3A",
            "specialite": "Informatique",
            "date_adhesion": "2025-01-15",
            "is_active": True,
            **overrides,
        }

    # -- List --

    async def test_list_members_empty(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_list_members(self, auth_client):
        await auth_client.post(f"{self.BASE}/", json=self._member_payload())
        resp = await auth_client.get(f"{self.BASE}/")
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    async def test_list_members_active_only(self, auth_client):
        await auth_client.post(f"{self.BASE}/", json=self._member_payload(is_active=True))
        await auth_client.post(f"{self.BASE}/", json=self._member_payload(is_active=False))
        resp = await auth_client.get(f"{self.BASE}/?active_only=true")
        assert len(resp.json()) == 1

    async def test_list_members_pagination(self, auth_client):
        for _ in range(3):
            await auth_client.post(f"{self.BASE}/", json=self._member_payload())
        resp = await auth_client.get(f"{self.BASE}/?skip=1&limit=1")
        assert len(resp.json()) == 1

    # -- Create --

    async def test_create_member(self, auth_client):
        payload = self._member_payload()
        resp = await auth_client.post(f"{self.BASE}/", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["nom"] == "Dupont"
        assert data["prenom"] == "Jean"
        assert data["email"] == payload["email"]
        assert "id" in data

    async def test_create_member_duplicate_email(self, auth_client):
        payload = self._member_payload()
        await auth_client.post(f"{self.BASE}/", json=payload)
        resp = await auth_client.post(f"{self.BASE}/", json=payload)
        assert resp.status_code == 409

    async def test_create_member_invalid_email(self, auth_client):
        resp = await auth_client.post(f"{self.BASE}/", json=self._member_payload(email="not-an-email"))
        assert resp.status_code == 422

    async def test_create_member_missing_fields(self, auth_client):
        resp = await auth_client.post(f"{self.BASE}/", json={"nom": "Only"})
        assert resp.status_code == 422

    # -- Get by ID --

    async def test_get_member(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._member_payload())
        member_id = create_resp.json()["id"]
        resp = await auth_client.get(f"{self.BASE}/{member_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == member_id

    async def test_get_member_not_found(self, auth_client):
        fake_id = str(uuid.uuid4())
        resp = await auth_client.get(f"{self.BASE}/{fake_id}")
        assert resp.status_code == 404

    # -- Update --

    async def test_update_member(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._member_payload())
        member_id = create_resp.json()["id"]
        resp = await auth_client.put(f"{self.BASE}/{member_id}", json={"nom": "Martin"})
        assert resp.status_code == 200
        assert resp.json()["nom"] == "Martin"

    async def test_update_member_not_found(self, auth_client):
        fake_id = str(uuid.uuid4())
        resp = await auth_client.put(f"{self.BASE}/{fake_id}", json={"nom": "X"})
        assert resp.status_code == 404

    async def test_update_member_accepts_graduate_year(self, auth_client):
        """Regression: 'Graduate' (8 chars) crashed against the old VARCHAR(5)
        annee column with a 500. The column is now VARCHAR(20)."""
        create_resp = await auth_client.post(
            f"{self.BASE}/", json=self._member_payload()
        )
        member_id = create_resp.json()["id"]
        resp = await auth_client.put(
            f"{self.BASE}/{member_id}", json={"annee": "Graduate"}
        )
        assert resp.status_code == 200
        assert resp.json()["annee"] == "Graduate"

    # -- Delete --

    async def test_delete_member(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._member_payload())
        member_id = create_resp.json()["id"]
        resp = await auth_client.delete(f"{self.BASE}/{member_id}")
        assert resp.status_code == 204
        # Verify gone
        resp = await auth_client.get(f"{self.BASE}/{member_id}")
        assert resp.status_code == 404

    async def test_delete_member_not_found(self, auth_client):
        fake_id = str(uuid.uuid4())
        resp = await auth_client.delete(f"{self.BASE}/{fake_id}")
        assert resp.status_code == 404

    # -- Nested: Skills --

    async def test_get_member_skills_empty(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._member_payload())
        member_id = create_resp.json()["id"]
        resp = await auth_client.get(f"{self.BASE}/{member_id}/skills")
        assert resp.status_code == 200
        assert resp.json() == []

    # -- Nested: Certifications --

    async def test_get_member_certifications_empty(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._member_payload())
        member_id = create_resp.json()["id"]
        resp = await auth_client.get(f"{self.BASE}/{member_id}/certifications")
        assert resp.status_code == 200
        assert resp.json() == []

    # -- Nested: Scores --

    async def test_get_member_scores_empty(self, auth_client):
        # A member created through the API gets an automatic score cache row
        # (auto-recompute), so "scores" is never empty for an API-created member.
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._member_payload())
        member_id = create_resp.json()["id"]
        resp = await auth_client.get(f"{self.BASE}/{member_id}/scores")
        assert resp.status_code == 200
        rows = resp.json()
        assert len(rows) == 1
        assert rows[0]["member_id"] == member_id


# ─── Skills ────────────────────────────────────────────────────────────────────

class TestSkillsAPI:
    BASE = "/api/v1/skills"

    def _skill_payload(self, **overrides):
        return {"nom": f"Python_{uuid.uuid4().hex[:6]}", **overrides}

    async def test_list_skills_empty(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_create_skill(self, auth_client):
        payload = self._skill_payload()
        resp = await auth_client.post(f"{self.BASE}/", json=payload)
        assert resp.status_code == 201
        data = resp.json()
        assert data["nom"] == payload["nom"]
        assert "id" in data

    async def test_create_skill_duplicate(self, auth_client):
        payload = self._skill_payload()
        await auth_client.post(f"{self.BASE}/", json=payload)
        resp = await auth_client.post(f"{self.BASE}/", json=payload)
        assert resp.status_code == 409

    async def test_get_skill(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._skill_payload())
        skill_id = create_resp.json()["id"]
        resp = await auth_client.get(f"{self.BASE}/{skill_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == skill_id

    async def test_get_skill_not_found(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/99999")
        assert resp.status_code == 404

    async def test_update_skill(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._skill_payload())
        skill_id = create_resp.json()["id"]
        resp = await auth_client.put(f"{self.BASE}/{skill_id}", json={"nom": "Rust"})
        assert resp.status_code == 200
        assert resp.json()["nom"] == "Rust"

    async def test_delete_skill(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._skill_payload())
        skill_id = create_resp.json()["id"]
        resp = await auth_client.delete(f"{self.BASE}/{skill_id}")
        assert resp.status_code == 204
        resp = await auth_client.get(f"{self.BASE}/{skill_id}")
        assert resp.status_code == 404

    async def test_list_skills_after_create(self, auth_client):
        await auth_client.post(f"{self.BASE}/", json=self._skill_payload())
        await auth_client.post(f"{self.BASE}/", json=self._skill_payload())
        resp = await auth_client.get(f"{self.BASE}/")
        assert len(resp.json()) == 2


# ─── Certifications ────────────────────────────────────────────────────────────

class TestCertificationsAPI:
    BASE = "/api/v1/certifications"

    async def _create_member(self, auth_client):
        resp = await auth_client.post("/api/v1/members/", json={
            "nom": "CertUser", "prenom": "Test",
            "email": f"cert.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "4A", "specialite": "Cyber",
            "date_adhesion": "2024-09-01", "is_active": True,
        })
        return resp.json()["id"]

    def _cert_payload(self, member_id, **overrides):
        return {
            "member_id": str(member_id),
            "nom": "AWS Solutions Architect",
            "date_obtention": "2025-03-15",
            "validee": False,
            **overrides,
        }

    async def test_list_certifications_empty(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_create_certification(self, auth_client):
        member_id = await self._create_member(auth_client)
        resp = await auth_client.post(f"{self.BASE}/", json=self._cert_payload(member_id))
        assert resp.status_code == 201
        data = resp.json()
        assert data["nom"] == "AWS Solutions Architect"
        assert data["validee"] is False

    async def test_get_certification(self, auth_client):
        member_id = await self._create_member(auth_client)
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._cert_payload(member_id))
        cert_id = create_resp.json()["id"]
        resp = await auth_client.get(f"{self.BASE}/{cert_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == cert_id

    async def test_get_certification_not_found(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/99999")
        assert resp.status_code == 404

    async def test_update_certification(self, auth_client):
        member_id = await self._create_member(auth_client)
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._cert_payload(member_id))
        cert_id = create_resp.json()["id"]
        resp = await auth_client.put(f"{self.BASE}/{cert_id}", json={"validee": True})
        assert resp.status_code == 200
        assert resp.json()["validee"] is True

    async def test_delete_certification(self, auth_client):
        member_id = await self._create_member(auth_client)
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._cert_payload(member_id))
        cert_id = create_resp.json()["id"]
        resp = await auth_client.delete(f"{self.BASE}/{cert_id}")
        assert resp.status_code == 204

    async def test_member_certifications_via_nested(self, auth_client):
        member_id = await self._create_member(auth_client)
        await auth_client.post(f"{self.BASE}/", json=self._cert_payload(member_id))
        resp = await auth_client.get(f"/api/v1/members/{member_id}/certifications")
        assert resp.status_code == 200
        assert len(resp.json()) == 1


# ─── Events ────────────────────────────────────────────────────────────────────

class TestEventsAPI:
    BASE = "/api/v1/events"

    def _event_payload(self, **overrides):
        return {
            "titre": "Hackathon 2026",
            "date": "2026-09-15",
            "type": "Workshop",
            **overrides,
        }

    async def test_list_events_empty(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_create_event(self, auth_client):
        resp = await auth_client.post(f"{self.BASE}/", json=self._event_payload())
        assert resp.status_code == 201
        data = resp.json()
        assert data["titre"] == "Hackathon 2026"
        assert data["type"] == "Workshop"

    async def test_get_event(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._event_payload())
        event_id = create_resp.json()["id"]
        resp = await auth_client.get(f"{self.BASE}/{event_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == event_id

    async def test_get_event_not_found(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/99999")
        assert resp.status_code == 404

    async def test_update_event(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._event_payload())
        event_id = create_resp.json()["id"]
        resp = await auth_client.put(f"{self.BASE}/{event_id}", json={"titre": "Renamed"})
        assert resp.status_code == 200
        assert resp.json()["titre"] == "Renamed"

    async def test_delete_event(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._event_payload())
        event_id = create_resp.json()["id"]
        resp = await auth_client.delete(f"{self.BASE}/{event_id}")
        assert resp.status_code == 204

    async def test_list_events_by_type(self, auth_client):
        await auth_client.post(f"{self.BASE}/", json=self._event_payload(type="Workshop"))
        await auth_client.post(f"{self.BASE}/", json=self._event_payload(type="Seminar"))
        resp = await auth_client.get(f"{self.BASE}/?event_type=Workshop")
        assert len(resp.json()) == 1

    async def test_event_participants_empty(self, auth_client):
        create_resp = await auth_client.post(f"{self.BASE}/", json=self._event_payload())
        event_id = create_resp.json()["id"]
        resp = await auth_client.get(f"{self.BASE}/{event_id}/participants")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_event_participants_not_found(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/99999/participants")
        assert resp.status_code == 404


# ─── Participations ────────────────────────────────────────────────────────────

class TestParticipationsAPI:
    BASE = "/api/v1/participations"

    async def _create_member_and_event(self, auth_client):
        m_resp = await auth_client.post("/api/v1/members/", json={
            "nom": "Part", "prenom": "User",
            "email": f"part.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "2A", "specialite": "AI",
            "date_adhesion": "2025-01-01", "is_active": True,
        })
        e_resp = await auth_client.post("/api/v1/events/", json={
            "titre": "Conf", "date": "2026-06-01", "type": "Conference",
        })
        return m_resp.json()["id"], e_resp.json()["id"]

    def _part_payload(self, event_id, **overrides):
        return {
            "event_id": event_id,
            "role": "Attendee",
            "date": "2026-06-01",
            **overrides,
        }

    async def test_list_participations_empty(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_create_participation(self, auth_client):
        member_id, event_id = await self._create_member_and_event(auth_client)
        resp = await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._part_payload(event_id),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["role"] == "Attendee"

    async def test_get_member_participations(self, auth_client):
        member_id, event_id = await self._create_member_and_event(auth_client)
        await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._part_payload(event_id),
        )
        resp = await auth_client.get(f"{self.BASE}/members/{member_id}")
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    async def test_delete_participation(self, auth_client):
        member_id, event_id = await self._create_member_and_event(auth_client)
        await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._part_payload(event_id),
        )
        resp = await auth_client.delete(f"{self.BASE}/members/{member_id}/events/{event_id}")
        assert resp.status_code == 204
        # Verify gone
        resp = await auth_client.get(f"{self.BASE}/members/{member_id}")
        assert len(resp.json()) == 0

    async def test_delete_participation_not_found(self, auth_client):
        member_id, event_id = await self._create_member_and_event(auth_client)
        resp = await auth_client.delete(f"{self.BASE}/members/{member_id}/events/{event_id}")
        assert resp.status_code == 404


# ─── Travel Grants ─────────────────────────────────────────────────────────────

class TestTravelGrantsAPI:
    BASE = "/api/v1/travel-grants"

    async def _create_member(self, auth_client):
        resp = await auth_client.post("/api/v1/members/", json={
            "nom": "Travel", "prenom": "User",
            "email": f"travel.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "5A", "specialite": "Networks",
            "date_adhesion": "2023-09-01", "is_active": True,
        })
        return resp.json()["id"]

    def _grant_payload(self, **overrides):
        return {
            "date_soumission": "2026-04-01",
            **overrides,
        }

    async def test_list_travel_grants_empty(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_create_travel_grant(self, auth_client):
        member_id = await self._create_member(auth_client)
        resp = await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._grant_payload(),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["statut"] == "Pending"

    async def test_get_member_grants(self, auth_client):
        member_id = await self._create_member(auth_client)
        await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._grant_payload(),
        )
        resp = await auth_client.get(f"{self.BASE}/members/{member_id}")
        assert resp.status_code == 200
        assert len(resp.json()) == 1

    async def test_update_travel_grant_status(self, auth_client):
        member_id = await self._create_member(auth_client)
        create_resp = await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._grant_payload(),
        )
        grant_id = create_resp.json()["id"]
        resp = await auth_client.put(f"{self.BASE}/{grant_id}", json={"statut": "Approved"})
        assert resp.status_code == 200
        assert resp.json()["statut"] == "Approved"

    async def test_update_travel_grant_not_found(self, auth_client):
        resp = await auth_client.put(f"{self.BASE}/99999", json={"statut": "Rejected"})
        assert resp.status_code == 404

    async def test_list_travel_grants_by_status(self, auth_client):
        member_id = await self._create_member(auth_client)
        create_resp = await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._grant_payload(),
        )
        grant_id = create_resp.json()["id"]
        await auth_client.put(f"{self.BASE}/{grant_id}", json={"statut": "Approved"})
        resp = await auth_client.get(f"{self.BASE}/?status=Approved")
        assert len(resp.json()) == 1


# ─── Engagement Scores ─────────────────────────────────────────────────────────

class TestEngagementAPI:
    BASE = "/api/v1/engagement-scores"

    async def _create_member(self, auth_client):
        resp = await auth_client.post("/api/v1/members/", json={
            "nom": "Score", "prenom": "User",
            "email": f"score.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "2A", "specialite": "ML",
            "date_adhesion": "2025-03-01", "is_active": True,
        })
        return resp.json()["id"]

    def _score_payload(self, **overrides):
        return {
            "score": 85.5,
            "date_calcul": "2026-07-01",
            "details": {"events_attended": 5, "certifications": 2},
            **overrides,
        }

    async def test_list_scores_empty(self, auth_client):
        resp = await auth_client.get(f"{self.BASE}/")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_create_score(self, auth_client):
        member_id = await self._create_member(auth_client)
        resp = await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._score_payload(),
        )
        assert resp.status_code == 201
        data = resp.json()
        assert data["score"] == 85.5
        assert data["details"]["events_attended"] == 5

    async def test_get_member_score(self, auth_client):
        member_id = await self._create_member(auth_client)
        await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._score_payload(),
        )
        resp = await auth_client.get(f"{self.BASE}/members/{member_id}")
        assert resp.status_code == 200
        assert resp.json()["score"] == 85.5

    async def test_get_member_score_not_found(self, auth_client, db_session):
        # A member inserted directly in the DB (no API hook) has no score row.
        member = Member(
            id=uuid.uuid4(),
            nom="Ghost",
            prenom="No",
            email=f"ghost.{uuid.uuid4().hex[:8]}@test.com",
            annee="2A",
            specialite="ML",
            date_adhesion=date(2025, 3, 1),
            is_active=True,
        )
        db_session.add(member)
        await db_session.flush()
        resp = await auth_client.get(f"{self.BASE}/members/{member.id}")
        assert resp.status_code == 404

    async def test_update_score(self, auth_client):
        member_id = await self._create_member(auth_client)
        await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json=self._score_payload(),
        )
        resp = await auth_client.put(
            f"{self.BASE}/members/{member_id}",
            json={"score": 92.0},
        )
        assert resp.status_code == 200
        assert resp.json()["score"] == 92.0

    async def test_update_score_not_found(self, auth_client, db_session):
        # A member inserted directly in the DB (no API hook) has no score row.
        member = Member(
            id=uuid.uuid4(),
            nom="Ghost",
            prenom="No",
            email=f"ghost.{uuid.uuid4().hex[:8]}@test.com",
            annee="2A",
            specialite="ML",
            date_adhesion=date(2025, 3, 1),
            is_active=True,
        )
        db_session.add(member)
        await db_session.flush()
        resp = await auth_client.put(
            f"{self.BASE}/members/{member.id}",
            json={"score": 50.0},
        )
        assert resp.status_code == 404

    async def test_score_without_details(self, auth_client):
        member_id = await self._create_member(auth_client)
        resp = await auth_client.post(
            f"{self.BASE}/members/{member_id}",
            json={"score": 70.0, "date_calcul": "2026-08-01"},
        )
        assert resp.status_code == 201
        assert resp.json()["score"] == 70.0
