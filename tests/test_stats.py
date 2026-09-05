"""
Integration tests for the dashboard stats endpoint.

Seeds members, engagement scores, and participations through the public
API, then checks the aggregation results of GET /api/v1/stats/dashboard.
"""
import uuid
from datetime import date

import pytest

BASE = "/api/v1/stats/dashboard"


def _today() -> str:
    return date.today().isoformat()


async def _create_member(auth_client, **overrides) -> str:
    resp = await auth_client.post(
        "/api/v1/members/",
        json={
            "nom": "Stats",
            "prenom": "User",
            "email": f"stats.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "2A",
            "specialite": "Data",
            "date_adhesion": _today(),
            "is_active": True,
            **overrides,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _score_member(auth_client, member_id: str, score: float) -> None:
    resp = await auth_client.post(
        f"/api/v1/engagement-scores/members/{member_id}",
        json={"score": score, "date_calcul": _today()},
    )
    assert resp.status_code == 201, resp.text


async def _participate(auth_client, member_id: str) -> None:
    ev_resp = await auth_client.post(
        "/api/v1/events/",
        json={"titre": "Stats event", "date": _today(), "type": "Workshop"},
    )
    assert ev_resp.status_code == 201, ev_resp.text
    part_resp = await auth_client.post(
        f"/api/v1/participations/members/{member_id}",
        json={"event_id": ev_resp.json()["id"], "role": "Attendee", "date": _today()},
    )
    assert part_resp.status_code == 201, part_resp.text


class TestDashboardStatsEmpty:
    async def test_empty_database(self, auth_client):
        resp = await auth_client.get(BASE)
        assert resp.status_code == 200
        data = resp.json()

        assert data["kpis"] == {
            "total_members": 0,
            "active_members": 0,
            "inactive_members": 0,
            "scored_members": 0,
            "avg_engagement": None,
            "at_risk_members": 0,
        }
        assert len(data["member_growth"]) == 14
        assert len(data["monthly_trend"]) == 12
        assert len(data["score_distribution"]) == 5
        assert data["top_members"] == []

        heatmap = data["heatmap"]
        assert len(heatmap["days"]) == 7
        assert len(heatmap["week_starts"]) == 12
        assert heatmap["counts"] == [[0] * 12 for _ in range(7)]


class TestDashboardStatsSeeded:
    async def test_kpis_and_rankings(self, auth_client):
        high = await _create_member(auth_client, prenom="Alice")
        low = await _create_member(auth_client, prenom="Bob")
        await _score_member(auth_client, high, 9.0)
        await _score_member(auth_client, low, 3.0)

        data = (await auth_client.get(BASE)).json()
        kpis = data["kpis"]

        assert kpis["total_members"] == 2
        assert kpis["active_members"] == 2
        assert kpis["inactive_members"] == 0
        assert kpis["scored_members"] == 2
        assert kpis["avg_engagement"] == 6.0
        assert kpis["at_risk_members"] == 1

        # Distribution: 9.0 lands in "8-10", 3.0 lands in "2-4".
        dist = {band["label"]: band["count"] for band in data["score_distribution"]}
        assert dist["8-10"] == 1
        assert dist["2-4"] == 1
        assert sum(dist.values()) == 2

        assert data["top_members"][0]["rank"] == 1
        assert data["top_members"][0]["score"] == 9.0
        assert data["top_members"][0]["prenom"] == "Alice"
        assert len(data["top_members"]) == 2

    async def test_growth_trend_and_heatmap(self, auth_client):
        member_id = await _create_member(auth_client)
        await _score_member(auth_client, member_id, 7.5)
        await _participate(auth_client, member_id)
        await _participate(auth_client, member_id)

        data = (await auth_client.get(BASE)).json()
        current_month = date.today().strftime("%Y-%m")

        # Member joined today -> current month bucket holds it.
        growth = {g["month"]: g["count"] for g in data["member_growth"]}
        assert growth[current_month] == 1

        # Both participations happened today -> last trend bucket counts them.
        trend = {t["month"]: t for t in data["monthly_trend"]}
        assert trend[current_month]["active_members"] == 1
        assert trend[current_month]["participations"] == 2

        # Heatmap covers the last 12 weeks including today.
        heatmap = data["heatmap"]
        total = sum(sum(row) for row in heatmap["counts"])
        assert total == 2

    async def test_members_without_scores_are_excluded(self, auth_client):
        await _create_member(auth_client)
        await _create_member(auth_client)

        data = (await auth_client.get(BASE)).json()
        assert data["kpis"]["total_members"] == 2
        assert data["kpis"]["scored_members"] == 0
        assert data["kpis"]["avg_engagement"] is None
        assert data["kpis"]["at_risk_members"] == 0
        assert data["top_members"] == []

    async def test_inactive_members_counted_separately(self, auth_client):
        member_id = await _create_member(auth_client, is_active=False)
        await _score_member(auth_client, member_id, 8.0)

        data = (await auth_client.get(BASE)).json()
        assert data["kpis"]["active_members"] == 0
        assert data["kpis"]["inactive_members"] == 1
        # Score still counts toward engagement metrics.
        assert data["kpis"]["scored_members"] == 1
        assert data["top_members"][0]["score"] == 8.0
