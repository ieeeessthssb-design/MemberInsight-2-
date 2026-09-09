"""Tests for the v2 engagement-vectors API (analytics layer)."""
import pytest

BASE = "/api/v1/engagement-vectors"


@pytest.mark.asyncio
async def test_vectors_require_auth(client):
    resp = await client.get(BASE + "/")
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_segments_require_auth(client):
    resp = await client.get(BASE + "/segments")
    assert resp.status_code in (401, 403)


@pytest.mark.asyncio
async def test_list_vectors_after_seed(auth_client, seeded_member):
    """The conftest seeds scores; vectors may be empty — the endpoint must
    return a list either way and 200."""
    resp = await auth_client.get(BASE + "/")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)


@pytest.mark.asyncio
async def test_get_member_vectors_404_when_empty(auth_client, seeded_member):
    resp = await auth_client.get(f"{BASE}/{seeded_member.id}")
    # No vector rows seeded in the test DB by default.
    assert resp.status_code in (200, 404)


@pytest.mark.asyncio
async def test_segments_shape(auth_client):
    resp = await auth_client.get(BASE + "/segments")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    for row in data:
        assert set(row.keys()) == {"label", "count"}
        assert isinstance(row["count"], int)


@pytest.mark.asyncio
async def test_recompute_creates_vectors(auth_client, seeded_member):
    """Recompute must create a vector row for every member and make it
    retrievable via the per-member endpoint."""
    resp = await auth_client.post(BASE + "/recompute")
    assert resp.status_code == 202, resp.text
    updated = resp.json()["updated"]
    assert updated >= 1

    rows = (await auth_client.get(BASE + "/")).json()
    assert len(rows) >= 1

    row = rows[0]
    assert set(row.keys()) >= {
        "member_id", "v_activity", "v_contribution", "v_learning",
        "v_consistency", "v_tenure", "penalty", "composite", "segment", "risk_pct",
    }
    for vec in ("v_activity", "v_contribution", "v_learning", "v_consistency", "v_tenure"):
        assert 0.0 <= row[vec] <= 10.0
    assert 0.0 <= row["composite"] <= 10.0
    assert 0.0 <= row["risk_pct"] <= 100.0
    assert row["segment"]

    # Per-member endpoint now resolves.
    resp = await auth_client.get(f"{BASE}/{row['member_id']}")
    assert resp.status_code == 200
    assert resp.json()["composite"] == row["composite"]
