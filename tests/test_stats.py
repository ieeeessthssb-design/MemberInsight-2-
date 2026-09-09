"""
Integration tests for the dashboard stats endpoint.

Seeds members, engagement scores, and participations through the public
API, then checks the aggregation results of GET /api/v1/stats/dashboard.
"""
import uuid
from datetime import date

import pytest

from src.api.crud import skill_crud
from src.api.schemas.skill import SkillCreate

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

        # Phase C composition buckets on an empty DB: the fixed year axis
        # (1A, 2A, 3A, Graduate) is still served (zero counts, like
        # member_growth), while the dynamic groups (specialties, skills) are
        # simply empty.
        assert data["members_by_year"] == [
            {"label": "1A", "count": 0},
            {"label": "2A", "count": 0},
            {"label": "3A", "count": 0},
            {"label": "5A", "count": 0},
        ]
        assert data["members_by_specialite"] == []
        assert data["top_skills"] == []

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
        # Every API-created member gets an automatic score row (0.0 for a
        # fresh member with no activity), so they all count as scored and
        # at-risk — previously they were silently excluded from the stats.
        await _create_member(auth_client)
        await _create_member(auth_client)

        data = (await auth_client.get(BASE)).json()
        assert data["kpis"]["total_members"] == 2
        assert data["kpis"]["scored_members"] == 2
        assert data["kpis"]["avg_engagement"] == 0.0
        assert data["kpis"]["at_risk_members"] == 2
        assert [t["score"] for t in data["top_members"]] == [0.0, 0.0]

    async def test_inactive_members_counted_separately(self, auth_client):
        member_id = await _create_member(auth_client, is_active=False)
        await _score_member(auth_client, member_id, 8.0)

        data = (await auth_client.get(BASE)).json()
        assert data["kpis"]["active_members"] == 0
        assert data["kpis"]["inactive_members"] == 1
        # Score still counts toward engagement metrics.
        assert data["kpis"]["scored_members"] == 1
        assert data["top_members"][0]["score"] == 8.0


class TestDashboardComposition:
    """Phase C: year / specialty breakdowns and the top-skills ranking."""

    async def test_members_by_year_ordered_1a_to_5a(self, auth_client):
        await _create_member(auth_client, annee="5A")
        await _create_member(auth_client, annee="1A")
        await _create_member(auth_client, annee="3A")
        await _create_member(auth_client, annee="3A")

        data = (await auth_client.get(BASE)).json()
        years = data["members_by_year"]
        assert [y["label"] for y in years] == ["1A", "2A", "3A", "5A"]
        counts = {y["label"]: y["count"] for y in years}
        assert counts == {"1A": 1, "2A": 0, "3A": 2, "5A": 1}

    async def test_members_by_specialite_count_desc_then_alpha(self, auth_client):
        await _create_member(auth_client, specialite="Data")
        await _create_member(auth_client, specialite="AI")
        await _create_member(auth_client, specialite="AI")
        await _create_member(auth_client, specialite="Web")

        data = (await auth_client.get(BASE)).json()
        specialties = data["members_by_specialite"]
        # Count desc first (AI=2), then alphabetical tiebreak (Data < Web).
        assert [(s["label"], s["count"]) for s in specialties] == [
            ("AI", 2),
            ("Data", 1),
            ("Web", 1),
        ]

    async def test_top_skills_ranking(self, auth_client, db_session):
        m1 = await _create_member(auth_client)
        m2 = await _create_member(auth_client)
        m3 = await _create_member(auth_client)

        skills = {}
        for nom in ("Python", "SQL", "Docker", "Arduino"):
            skills[nom] = await skill_crud.create(
                db_session, obj_in=SkillCreate(nom=nom)
            )
        # Python: 3 members, SQL: 2, Docker/Arduino: 1 each.
        for member_id in (m1, m2, m3):
            await skill_crud.add_member_skill(
                db_session, member_id=member_id, skill_id=skills["Python"].id
            )
        for member_id in (m1, m2):
            await skill_crud.add_member_skill(
                db_session, member_id=member_id, skill_id=skills["SQL"].id
            )
        await skill_crud.add_member_skill(
            db_session, member_id=m1, skill_id=skills["Docker"].id
        )
        await skill_crud.add_member_skill(
            db_session, member_id=m3, skill_id=skills["Arduino"].id
        )
        await db_session.flush()

        data = (await auth_client.get(BASE)).json()
        assert [(t["skill"], t["count"]) for t in data["top_skills"]] == [
            ("Python", 3),
            ("SQL", 2),
            ("Arduino", 1),
            ("Docker", 1),
        ]

    async def test_top_skills_capped_at_10(self, auth_client, db_session):
        member_id = await _create_member(auth_client)
        for i in range(11):
            skill = await skill_crud.create(
                db_session, obj_in=SkillCreate(nom=f"Skill{i:02d}")
            )
            await skill_crud.add_member_skill(
                db_session, member_id=member_id, skill_id=skill.id
            )
        await db_session.flush()

        data = (await auth_client.get(BASE)).json()
        # Top-10 cap: Skill00..Skill09 survive, Skill10 is dropped.
        assert len(data["top_skills"]) == 10
        assert [t["skill"] for t in data["top_skills"]] == [
            f"Skill{i:02d}" for i in range(10)
        ]
