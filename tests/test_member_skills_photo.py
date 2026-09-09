"""Tests for the new member-detail endpoints:

- POST   /members/{id}/skills/{skill_id}   (assign, idempotent)
- DELETE /members/{id}/skills/{skill_id}   (detach)
- photo field on create / update / profile
"""
import uuid

import pytest


@pytest.mark.asyncio
class TestMemberSkillAssignment:
    async def test_assign_skill_to_member(self, auth_client, seeded_member, seeded_skill):
        r = await auth_client.post(f"/api/v1/members/{seeded_member.id}/skills/{seeded_skill.id}")
        assert r.status_code == 201
        names = [s["nom"] for s in r.json()]
        assert seeded_skill.nom in names

    async def test_assign_skill_is_idempotent(self, auth_client, seeded_member, seeded_skill):
        r1 = await auth_client.post(f"/api/v1/members/{seeded_member.id}/skills/{seeded_skill.id}")
        assert r1.status_code == 201
        r2 = await auth_client.post(f"/api/v1/members/{seeded_member.id}/skills/{seeded_skill.id}")
        assert r2.status_code == 201
        names = [s["nom"] for s in r2.json()]
        assert names.count(seeded_skill.nom) == 1

    async def test_remove_skill_from_member(self, auth_client, seeded_member, seeded_skill):
        await auth_client.post(f"/api/v1/members/{seeded_member.id}/skills/{seeded_skill.id}")
        r = await auth_client.delete(f"/api/v1/members/{seeded_member.id}/skills/{seeded_skill.id}")
        assert r.status_code == 200
        names = [s["nom"] for s in r.json()]
        assert seeded_skill.nom not in names

    async def test_remove_unattached_skill_returns_404(self, auth_client, seeded_member, seeded_skill):
        r = await auth_client.delete(f"/api/v1/members/{seeded_member.id}/skills/{seeded_skill.id}")
        assert r.status_code == 404

    async def test_assign_unknown_skill_returns_404(self, auth_client, seeded_member):
        r = await auth_client.post(f"/api/v1/members/{seeded_member.id}/skills/99999")
        assert r.status_code == 404

    async def test_assign_skill_to_unknown_member_returns_404(self, auth_client, seeded_skill):
        fake = uuid.uuid4()
        r = await auth_client.post(f"/api/v1/members/{fake}/skills/{seeded_skill.id}")
        assert r.status_code == 404


@pytest.mark.asyncio
class TestMemberPhoto:
    async def test_create_member_with_photo(self, auth_client):
        payload = {
            "nom": "Photo",
            "prenom": "Test",
            "email": f"photo.{uuid.uuid4().hex[:6]}@test.com",
            "annee": "1A",
            "specialite": "AI",
            "date_adhesion": "2026-01-15",
            "is_active": True,
            "photo": "data:image/png;base64,AAAA",
        }
        r = await auth_client.post("/api/v1/members/", json=payload)
        assert r.status_code == 201
        assert r.json()["photo"] == "data:image/png;base64,AAAA"

    async def test_update_member_photo(self, auth_client, seeded_member):
        r = await auth_client.put(
            f"/api/v1/members/{seeded_member.id}",
            json={"photo": "https://example.com/pic.jpg"},
        )
        assert r.status_code == 200
        assert r.json()["photo"] == "https://example.com/pic.jpg"

    async def test_photo_in_profile(self, auth_client, seeded_member):
        await auth_client.put(
            f"/api/v1/members/{seeded_member.id}",
            json={"photo": "https://example.com/pic.jpg"},
        )
        r = await auth_client.get(f"/api/v1/members/{seeded_member.id}/profile")
        assert r.status_code == 200
        assert r.json()["photo"] == "https://example.com/pic.jpg"
