"""Integration tests for POST /api/v1/engagement-scores/recalculate.

The endpoint recomputes engagement scores from the database state using the
official barème (src/datascience_partie/scoring.py) and appends a new row per
member, preserving score history (ADR-0002).
"""
import uuid
from datetime import date, timedelta

RECALC = "/api/v1/engagement-scores/recalculate"


async def _create_member(auth_client, **overrides) -> str:
    resp = await auth_client.post(
        "/api/v1/members/",
        json={
            "nom": "Recalc",
            "prenom": "User",
            "email": f"recalc.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "2A",
            "specialite": "Data",
            "date_adhesion": date.today().isoformat(),
            "is_active": True,
            **overrides,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _add_participation(auth_client, member_id: str) -> int:
    ev = await auth_client.post(
        "/api/v1/events/",
        json={"titre": "Recalc event", "date": date.today().isoformat(), "type": "Workshop"},
    )
    assert ev.status_code == 201, ev.text
    part = await auth_client.post(
        f"/api/v1/participations/members/{member_id}",
        json={"event_id": ev.json()["id"], "role": "Participant", "date": date.today().isoformat()},
    )
    assert part.status_code == 201, part.text
    return ev.json()["id"]


async def _add_validated_cert(auth_client, member_id: str) -> None:
    resp = await auth_client.post(
        "/api/v1/certifications/",
        json={
            "member_id": member_id,
            "nom": "Recalc Cert",
            "date_obtention": date.today().isoformat(),
            "validee": True,
        },
    )
    assert resp.status_code == 201, resp.text


async def _add_travel_grant(auth_client, member_id: str) -> None:
    resp = await auth_client.post(
        f"/api/v1/travel-grants/members/{member_id}",
        json={"date_soumission": date.today().isoformat()},
    )
    assert resp.status_code == 201, resp.text


class TestRecalculate:
    async def test_empty_database_returns_zero(self, auth_client):
        resp = await auth_client.post(RECALC)
        assert resp.status_code == 200
        assert resp.json() == {"recalculated": 0}

    async def test_score_follows_the_bareme(self, auth_client):
        # member joined today (0 seniority), recent participation, validated
        # cert and a travel grant -> 1.0 + 1.5 + 1.0 = 3.5, no penalty.
        member_id = await _create_member(auth_client)
        await _add_participation(auth_client, member_id)
        await _add_validated_cert(auth_client, member_id)
        await _add_travel_grant(auth_client, member_id)

        resp = await auth_client.post(RECALC)
        assert resp.json() == {"recalculated": 1}

        scores = (await auth_client.get(f"/api/v1/members/{member_id}/scores")).json()
        # 1 auto row per mutation (create, participation, cert, grant) + this
        # manual recalc row; the latest row carries the barème result.
        assert len(scores) == 5
        latest = scores[-1]
        assert latest["score"] == 3.5
        assert latest["details"]["events"] == 1
        assert latest["details"]["certifications"] == 1
        assert latest["details"]["travel_grants"] == 1
        assert latest["details"]["inactive"] is False

    async def test_recalculate_appends_history(self, auth_client):
        member_id = await _create_member(auth_client)
        await _add_participation(auth_client, member_id)

        await auth_client.post(RECALC)
        await auth_client.post(RECALC)

        scores = (await auth_client.get(f"/api/v1/members/{member_id}/scores")).json()
        # create (0.0) + participation auto rows, then the 2 manual recalc rows.
        assert len(scores) == 4
        assert scores[0]["score"] == 0.0  # fresh member before any activity
        # The manual recalc rows carry the barème result after the participation.
        assert [s["score"] for s in scores[-2:]] == [1.0, 1.0]

    async def test_inactive_member_gets_penalty(self, auth_client):
        # Member with no participation at all -> inactivity penalty, clamped to 0.
        member_id = await _create_member(auth_client)
        await auth_client.post(RECALC)

        scores = (await auth_client.get(f"/api/v1/members/{member_id}/scores")).json()
        assert len(scores) == 2  # auto row on create + this manual recalc row
        assert scores[-1]["score"] == 0.0
        assert scores[-1]["details"]["inactive"] is True

    async def test_single_member_recalculate(self, auth_client):
        m1 = await _create_member(auth_client)
        m2 = await _create_member(auth_client)
        await _add_participation(auth_client, m1)

        resp = await auth_client.post(f"{RECALC}/{m1}")
        assert resp.status_code == 200
        assert resp.json() == {"recalculated": 1}

        # m1: create + participation auto rows + manual recalc = 3 rows.
        assert len((await auth_client.get(f"/api/v1/members/{m1}/scores")).json()) == 3
        # m2: only the auto row from its creation.
        assert len((await auth_client.get(f"/api/v1/members/{m2}/scores")).json()) == 1

    async def test_single_member_unknown_returns_404(self, auth_client):
        resp = await auth_client.post(f"{RECALC}/{uuid.uuid4()}")
        assert resp.status_code == 404

    async def test_organizer_role_earns_double_points(self, auth_client):
        member_id = await _create_member(auth_client)
        ev = await auth_client.post(
            "/api/v1/events/",
            json={"titre": "Org event", "date": date.today().isoformat(), "type": "Hackathon"},
        )
        assert ev.status_code == 201, ev.text
        part = await auth_client.post(
            f"/api/v1/participations/members/{member_id}",
            json={
                "event_id": ev.json()["id"],
                "role": "Organizer",
                "date": date.today().isoformat(),
            },
        )
        assert part.status_code == 201, part.text

        await auth_client.post(RECALC)
        scores = (await auth_client.get(f"/api/v1/members/{member_id}/scores")).json()
        assert scores[-1]["score"] == 2.0  # ORGANIZER_POINTS
        assert scores[-1]["details"]["organizer_events"] == 1

    async def test_future_only_activity_is_ignored(self, auth_client):
        # Future event (2027) -> participation ignored, penalty applies.
        member_id = await _create_member(auth_client)
        ev = await auth_client.post(
            "/api/v1/events/",
            json={"titre": "Future event", "date": "2027-06-01", "type": "Workshop"},
        )
        assert ev.status_code == 201, ev.text
        part = await auth_client.post(
            f"/api/v1/participations/members/{member_id}",
            json={"event_id": ev.json()["id"], "role": "Participant", "date": "2027-06-01T12:00:00"},
        )
        assert part.status_code == 201, part.text

        await auth_client.post(RECALC)
        scores = (await auth_client.get(f"/api/v1/members/{member_id}/scores")).json()
        assert scores[0]["score"] == 0.0
        assert scores[0]["details"]["inactive"] is True
        assert scores[0]["details"]["events"] == 0

    async def test_repeated_recalculations_append_rows(self, auth_client):
        member_id = await _create_member(auth_client)
        for _ in range(3):
            await auth_client.post(RECALC)
        scores = (await auth_client.get(f"/api/v1/members/{member_id}/scores")).json()
        assert len(scores) == 4  # auto row on create + 3 manual recalc rows
        # All share the same barème result; latest is served first by date.
        assert {s["score"] for s in scores} == {0.0}
        dates = [s["date_calcul"] for s in scores]
        assert len(set(dates)) == 4  # distinct timestamps = true history

    async def test_details_seniority_reflects_old_member(self, auth_client):
        # A member who joined ~2 years ago accumulates 4 semesters (+2.0)
        # and still needs the recent-participation point -> 3.0 total.
        # 740 days ≈ 24.3 months -> 4 semesters (+2.0) + participation (+1) = 3.0.
        old_date = (date.today() - timedelta(days=740)).isoformat()
        member_id = await _create_member(auth_client, date_adhesion=old_date)
        await _add_participation(auth_client, member_id)

        await auth_client.post(RECALC)
        scores = (await auth_client.get(f"/api/v1/members/{member_id}/scores")).json()
        assert scores[-1]["details"]["seniority_semesters"] == 4
        assert scores[-1]["score"] == 1.0 + 4 * 0.5

    async def test_requires_authentication(self, client):
        resp = await client.post(RECALC)
        assert resp.status_code == 401