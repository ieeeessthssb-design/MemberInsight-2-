"""E2E: a new member's engagement score must grow with activity.

Regression: engagement scores are a derived cache (ADR-0002) that was only
refreshed by the manual ``POST /engagement-scores/recalculate`` endpoint or
the seed. Creating a member, enrolling them in an event or granting a
certification never refreshed the cache, so a new member's score stayed
0.0/None forever — regardless of their actual activity.

This test drives the real API (JWT + RBAC included) through the exact
officer workflow: create member → enroll in events → add a certification →
remove an enrollment, asserting the 0-10 barème after every step.
"""
import uuid
from datetime import date

BASE_MEMBERS = "/api/v1/members"
BASE_EVENTS = "/api/v1/events"
BASE_PART = "/api/v1/participations/members"
BASE_CERTS = "/api/v1/certifications"


class TestNewMemberScoreFlow:
    async def _create_member(self, client, **overrides):
        payload = {
            "nom": "Doe",
            "prenom": "Jane",
            "email": f"jane.{uuid.uuid4().hex[:8]}@club.io",
            "annee": "1A",
            "specialite": "AI",
            "date_adhesion": date.today().isoformat(),
            "is_active": True,
        }
        payload.update(overrides)
        resp = await client.post(f"{BASE_MEMBERS}/", json=payload)
        assert resp.status_code == 201, resp.text
        return resp.json()

    async def _create_event(self, client):
        resp = await client.post(
            f"{BASE_EVENTS}/",
            json={
                "titre": f"E2E Event {uuid.uuid4().hex[:6]}",
                "date": date.today().isoformat(),
                "type": "Workshop",
            },
        )
        assert resp.status_code == 201, resp.text
        return resp.json()

    async def _score(self, client, member_id):
        resp = await client.get(f"{BASE_MEMBERS}/{member_id}/profile")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["current_score"] is not None
        return body["current_score"]

    async def test_new_member_score_grows_with_activity(self, auth_client):
        member = await self._create_member(auth_client)
        event = await self._create_event(auth_client)

        # A brand-new member has a score row at 0.0 (not null/absent).
        assert await self._score(auth_client, member["id"]) == 0.0

        # 1st participation as Participant -> +1.0
        resp = await auth_client.post(
            f"{BASE_PART}/{member['id']}",
            json={
                "event_id": event["id"],
                "role": "Participant",
                "date": f"{date.today().isoformat()}T10:00:00",
            },
        )
        assert resp.status_code == 201, resp.text
        assert await self._score(auth_client, member["id"]) == 1.0

        # Validated certification -> +1.5
        resp = await auth_client.post(
            f"{BASE_CERTS}/",
            json={
                "member_id": member["id"],
                "nom": "IEEE AI Fundamentals",
                "date_obtention": date.today().isoformat(),
                "validee": True,
            },
        )
        assert resp.status_code == 201, resp.text
        assert await self._score(auth_client, member["id"]) == 2.5

        # A second event as Organizer -> +2.0
        event2 = await self._create_event(auth_client)
        resp = await auth_client.post(
            f"{BASE_PART}/{member['id']}",
            json={
                "event_id": event2["id"],
                "role": "Organizer",
                "date": f"{date.today().isoformat()}T10:00:00",
            },
        )
        assert resp.status_code == 201, resp.text
        assert await self._score(auth_client, member["id"]) == 4.5

        # A Travel Grant application -> +1.0
        resp = await auth_client.post(
            f"/api/v1/travel-grants/members/{member['id']}",
            json={
                "date_soumission": date.today().isoformat(),
                "statut": "pending",
            },
        )
        assert resp.status_code == 201, resp.text
        assert await self._score(auth_client, member["id"]) == 5.5

        # Un-enrolling from the first event lowers the score again.
        resp = await auth_client.delete(
            f"{BASE_PART}/{member['id']}/events/{event['id']}"
        )
        assert resp.status_code == 204, resp.text
        assert await self._score(auth_client, member["id"]) == 4.5

        # Deleting a validated certification lowers the score by -1.5.
        certs = await auth_client.get(f"{BASE_CERTS}/")
        cert_id = next(c["id"] for c in certs.json() if c["member_id"] == member["id"])
        resp = await auth_client.delete(f"{BASE_CERTS}/{cert_id}")
        assert resp.status_code == 204, resp.text
        assert await self._score(auth_client, member["id"]) == 3.0

    async def test_unvalidated_certification_does_not_count(self, auth_client):
        """The barème only rewards *validated* certifications (+1.5)."""
        member = await self._create_member(auth_client)
        event = await self._create_event(auth_client)
        # Give the member one participation so the inactivity penalty (-1)
        # does not confound the certification assertion.
        await auth_client.post(
            f"{BASE_PART}/{member['id']}",
            json={
                "event_id": event["id"],
                "role": "Participant",
                "date": f"{date.today().isoformat()}T10:00:00",
            },
        )
        assert await self._score(auth_client, member["id"]) == 1.0

        # An unvalidated certification does not count.
        resp = await auth_client.post(
            f"{BASE_CERTS}/",
            json={
                "member_id": member["id"],
                "nom": "Not Yet Validated",
                "date_obtention": date.today().isoformat(),
                "validee": False,
            },
        )
        assert resp.status_code == 201, resp.text
        assert await self._score(auth_client, member["id"]) == 1.0

        # Toggle it to validated -> +1.5
        cert_id = resp.json()["id"]
        resp = await auth_client.put(
            f"{BASE_CERTS}/{cert_id}", json={"validee": True}
        )
        assert resp.status_code == 200, resp.text
        assert await self._score(auth_client, member["id"]) == 2.5

    async def test_manual_recalculate_endpoint_still_works(self, auth_client):
        member = await self._create_member(auth_client)
        resp = await auth_client.post(
            f"/api/v1/engagement-scores/recalculate/{member['id']}"
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["recalculated"] == 1
        # History is preserved: the profile now holds 2 score rows (auto + manual).
        profile = (await auth_client.get(f"{BASE_MEMBERS}/{member['id']}/profile")).json()
        assert len(profile["score_history"]) == 2