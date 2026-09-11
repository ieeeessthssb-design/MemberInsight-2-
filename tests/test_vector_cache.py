"""Regression tests for the v2 engagement-vector cache pipeline.

Guards the two production bugs found when no member showed the
radar / segment / attrition widgets on their profile:

1. ``POST /engagement-vectors/recompute`` built empty certifications and
   skills frames, silently zeroing ``v_learning`` for every member —
   the service must now read the real tables.
2. A fresh deployment had an empty ``engagement_vectors`` table (nothing
   populated it), so ``GET /engagement-vectors/{member_id}`` 404'd for
   everyone and the frontend hid the widgets. ``init_db`` now populates
   the cache when empty (``populate_vector_cache_if_empty``).
"""
import uuid
from datetime import date, timedelta

import pytest
from sqlalchemy import select

from src.api.services.vector_cache import (
    populate_vector_cache_if_empty,
    recompute_vector_cache,
)

BASE = "/api/v1/engagement-vectors"


async def _create_member(auth_client, **overrides) -> str:
    resp = await auth_client.post(
        "/api/v1/members/",
        json={
            "nom": "Vector",
            "prenom": "User",
            "email": f"vector.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "2A",
            "specialite": "Data",
            "date_adhesion": (date.today() - timedelta(days=400)).isoformat(),
            "is_active": True,
            **overrides,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _add_event_and_participation(auth_client, member_id: str, days_ago: int = 5, role: str = "Participant") -> None:
    ev = await auth_client.post(
        "/api/v1/events/",
        json={
            "titre": f"Vector event {uuid.uuid4().hex[:6]}",
            "date": (date.today() - timedelta(days=days_ago)).isoformat(),
            "type": "Workshop",
        },
    )
    assert ev.status_code == 201, ev.text
    part = await auth_client.post(
        f"/api/v1/participations/members/{member_id}",
        json={
            "event_id": ev.json()["id"],
            "role": role,
            "date": (date.today() - timedelta(days=days_ago)).isoformat(),
        },
    )
    assert part.status_code == 201, part.text


async def _add_validated_cert(auth_client, member_id: str) -> None:
    resp = await auth_client.post(
        "/api/v1/certifications/",
        json={
            "member_id": member_id,
            "nom": f"Cert {uuid.uuid4().hex[:6]}",
            "date_obtention": (date.today() - timedelta(days=30)).isoformat(),
            "validee": True,
        },
    )
    assert resp.status_code == 201, resp.text


class TestRecomputeEndpointUsesFullData:
    async def test_recompute_then_member_vectors_resolve(self, auth_client):
        """After recompute, the per-member endpoint must return 200 with
        the full widget payload (segment + risk included)."""
        member_id = await _create_member(auth_client)
        await _add_event_and_participation(auth_client, member_id)
        await _add_validated_cert(auth_client, member_id)

        resp = await auth_client.post(BASE + "/recompute")
        assert resp.status_code == 202, resp.text
        assert resp.json()["updated"] >= 1

        resp = await auth_client.get(f"{BASE}/{member_id}")
        assert resp.status_code == 200, resp.text
        row = resp.json()
        assert row["segment"]
        assert 0.0 <= row["risk_pct"] <= 100.0

    async def test_v_learning_counts_certifications(self, auth_client):
        """v_learning must be strictly positive when the member holds a
        validated certification (the old endpoint code fed an empty certs
        frame and zeroed it)."""
        member_id = await _create_member(auth_client)
        await _add_validated_cert(auth_client, member_id)

        await auth_client.post(BASE + "/recompute")
        row = (await auth_client.get(f"{BASE}/{member_id}")).json()
        assert row["v_learning"] > 0.0, "certified member must have v_learning > 0"


class TestInitDbCachePopulation:
    async def test_populate_when_empty(self, db_session, seeded_member):
        """Empty cache + members present → recompute runs and rows exist."""
        populated = await populate_vector_cache_if_empty(db_session)
        assert populated is True

        from src.api.models import EngagementVector

        rows = (await db_session.execute(select(EngagementVector))).scalars().all()
        assert len(rows) >= 1
        assert rows[0].segment

    async def test_skipped_when_already_populated(self, db_session, seeded_member):
        """Idempotency: a second call with rows present must be a no-op."""
        assert await populate_vector_cache_if_empty(db_session) is True
        from src.api.models import EngagementVector

        before = len((await db_session.execute(select(EngagementVector))).scalars().all())

        assert await populate_vector_cache_if_empty(db_session) is False

        after = len((await db_session.execute(select(EngagementVector))).scalars().all())
        assert after == before

    async def test_no_members_no_crash(self, db_session):
        """Empty branch (no members at all) → no-op, no exception."""
        assert await populate_vector_cache_if_empty(db_session) is False
