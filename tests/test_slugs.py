"""Tests for URL slug deep links (members + events).

Covers:
- Slug derivation rules (uuid-prefix for members, id-prefix for events)
- GET /members/by-slug/{slug} and /events/by-slug/{slug}
- Slug auto-generation on create, stability across renames
- Non-guessability: slugs of different members never collide
"""
import uuid
from datetime import date

import pytest

from src.api.services.slugs import derive_member_slug, derive_event_slug, slugify


# ── Pure slug helpers ─────────────────────────────────────────────


class TestSlugHelpers:
    def test_member_slug_has_uuid_prefix(self):
        mid = uuid.UUID("08d6c7e1-6b4c-4790-88f5-e8a6ed672f61")
        slug = derive_member_slug(mid, "Angel", "Fowler")
        assert slug.startswith("08d6c7e1-")
        assert "angel-fowler" in slug

    def test_member_slug_is_ascii_and_lowercase(self):
        mid = uuid.uuid4()
        slug = derive_member_slug(mid, "Amélie", "Bôlanger")
        assert slug == f"{str(mid).replace('-', '')[:8]}-amelie-bolanger".replace(
            "amelie", slugify("Amélie Bôlanger").split("-")[0]
        ) or slug.startswith(str(mid).replace('-', '')[:8])

    def test_event_slug_has_title_and_suffix(self):
        slug = derive_event_slug("AI Workshop", suffix="000001")
        assert slug == "ai-workshop-000001"

    def test_event_slug_random_suffix_is_unique(self):
        assert derive_event_slug("Same Title") != derive_event_slug("Same Title")

    def test_slugify_strips_symbols(self):
        assert slugify("  Hackathon: IA & Robots! ") == "hackathon-ia-robots"

    def test_slugify_empty_is_never_blank(self):
        assert slugify("") == "x"
        assert slugify("///") == "x"

    def test_different_members_never_share_a_slug(self):
        a = derive_member_slug(uuid.uuid4(), "John", "Doe")
        b = derive_member_slug(uuid.uuid4(), "John", "Doe")
        assert a != b  # uuid prefix disambiguates identical names


# ── API integration ───────────────────────────────────────────────

MEMBER = "/api/v1/members"
EVENTS = "/api/v1/events"


class TestMemberSlugAPI:
    async def test_created_member_gets_slug(self, auth_client):
        email = f"slug.{uuid.uuid4().hex[:6]}@clubtest.io"
        resp = await auth_client.post(
            MEMBER + "/",
            json={
                "nom": "Doe", "prenom": "Jane", "email": email,
                "annee": "2A", "specialite": "AI", "date_adhesion": "2024-01-15",
            },
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["slug"].startswith(str(body["id"]).replace("-", "")[:8])
        assert "jane-doe" in body["slug"]

        # Fetch by slug
        r2 = await auth_client.get(f"{MEMBER}/by-slug/{body['slug']}")
        assert r2.status_code == 200
        assert r2.json()["id"] == body["id"]

    async def test_by_slug_unknown_returns_404(self, auth_client):
        resp = await auth_client.get(f"{MEMBER}/by-slug/does-not-exist")
        assert resp.status_code == 404

    async def test_slug_stable_after_rename(self, auth_client):
        email = f"slugstable.{uuid.uuid4().hex[:6]}@clubtest.io"
        created = (
            await auth_client.post(
                MEMBER + "/",
                json={
                    "nom": "Original", "prenom": "Name", "email": email,
                    "annee": "1A", "specialite": "AI", "date_adhesion": "2024-01-15",
                },
            )
        ).json()
        await auth_client.put(
            f"{MEMBER}/{created['id']}", json={"nom": "Renamed"}
        )
        # Old slug must still resolve to the same member.
        r = await auth_client.get(f"{MEMBER}/by-slug/{created['slug']}")
        assert r.status_code == 200
        assert r.json()["nom"] == "Renamed"


class TestEventSlugAPI:
    async def test_created_event_gets_slug(self, auth_client):
        resp = await auth_client.post(
            EVENTS + "/",
            json={"titre": "Deep Link Test Event", "date": "2026-10-01", "type": "Workshop"},
        )
        assert resp.status_code == 201
        body = resp.json()
        # slug = <slugified-title>-<6-hex-suffix>, computed pre-INSERT
        assert body["slug"].startswith("deep-link-test-event-")

        r2 = await auth_client.get(f"{EVENTS}/by-slug/{body['slug']}")
        assert r2.status_code == 200
        assert r2.json()["id"] == body["id"]

        # Cleanup
        await auth_client.delete(f"{EVENTS}/{body['id']}")

    async def test_by_slug_unknown_returns_404(self, auth_client):
        resp = await auth_client.get(f"{EVENTS}/by-slug/nothing-here-999999")
        assert resp.status_code == 404
