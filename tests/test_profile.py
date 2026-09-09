"""Tests for the Phase D member profile aggregate and recommendations.

Covers:
- GET /api/v1/members/{id}/profile (composition, ordering, empty member)
- GET /api/v1/members/{id}/recommendations (rule cases: missing
  certification, inactive/at-risk member, engaged active member)
- Unit tests of the pure build_recommendations() rules
"""
import uuid
from datetime import date, datetime, timedelta

import pytest

from src.api.crud import skill_crud
from src.api.schemas.skill import SkillCreate
from src.api.services.recommendations import (
    AT_RISK_THRESHOLD,
    FEW_PARTICIPATIONS_THRESHOLD,
    UPCOMING_EVENTS_LIMIT,
    build_recommendations,
)

PROFILE_BASE = "/api/v1/members"


def _iso(d: date) -> str:
    return d.isoformat()


async def _create_member(auth_client, **overrides) -> str:
    resp = await auth_client.post(
        f"{PROFILE_BASE}/",
        json={
            "nom": "Profile",
            "prenom": "User",
            "email": f"profile.{uuid.uuid4().hex[:8]}@test.com",
            "annee": "2A",
            "specialite": "Data Science",
            "date_adhesion": _iso(date.today() - timedelta(days=400)),
            "is_active": True,
            **overrides,
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _score_member(auth_client, member_id: str, score: float, day: date) -> None:
    resp = await auth_client.post(
        f"/api/v1/engagement-scores/members/{member_id}",
        json={"score": score, "date_calcul": _iso(day)},
    )
    assert resp.status_code == 201, resp.text


async def _add_cert(
    auth_client, member_id: str, nom: str, validee: bool, day: date | None = None
) -> None:
    resp = await auth_client.post(
        "/api/v1/certifications/",
        json={
            "member_id": member_id,
            "nom": nom,
            "date_obtention": _iso(day or (date.today() - timedelta(days=30))),
            "validee": validee,
        },
    )
    assert resp.status_code == 201, resp.text


async def _add_event(
    auth_client, titre: str, day: date
) -> int:
    resp = await auth_client.post(
        "/api/v1/events/",
        json={"titre": titre, "date": _iso(day), "type": "Workshop"},
    )
    assert resp.status_code == 201, resp.text
    return resp.json()["id"]


async def _participate(auth_client, member_id: str, event_id: int, day: date) -> None:
    resp = await auth_client.post(
        f"/api/v1/participations/members/{member_id}",
        json={
            "event_id": event_id,
            "role": "Attendee",
            "date": datetime.combine(day, datetime.min.time()).isoformat(),
        },
    )
    assert resp.status_code == 201, resp.text


class TestMemberProfile:
    async def test_full_aggregate(self, auth_client, db_session):
        member_id = await _create_member(auth_client)

        # Skills (no HTTP route to link -> CRUD, like the stats tests).
        for nom in ("Python", "SQL"):
            skill = await skill_crud.create(db_session, obj_in=SkillCreate(nom=nom))
            await skill_crud.add_member_skill(
                db_session, member_id=member_id, skill_id=skill.id
            )
        await db_session.flush()

        # Certifications: one validated (older), one pending (recent).
        await _add_cert(
            auth_client,
            member_id,
            "IEEE Data Analytics",
            True,
            date.today() - timedelta(days=60),
        )
        await _add_cert(
            auth_client,
            member_id,
            "Pending Cert",
            False,
            date.today() - timedelta(days=10),
        )

        # Two participations on distinct past dates.
        ev_old = await _add_event(
            auth_client, "Old Workshop", date.today() - timedelta(days=20)
        )
        ev_new = await _add_event(
            auth_client, "New Workshop", date.today() - timedelta(days=5)
        )
        await _participate(
            auth_client, member_id, ev_old, date.today() - timedelta(days=20)
        )
        await _participate(
            auth_client, member_id, ev_new, date.today() - timedelta(days=5)
        )

        # Two score-history entries, oldest first.
        await _score_member(
            auth_client, member_id, 3.0, date.today() - timedelta(days=10)
        )
        await _score_member(
            auth_client, member_id, 6.5, date.today() - timedelta(days=1)
        )

        resp = await auth_client.get(f"{PROFILE_BASE}/{member_id}/profile")
        assert resp.status_code == 200, resp.text
        data = resp.json()

        assert data["prenom"] == "User"
        assert data["specialite"] == "Data Science"
        assert data["skills"] == ["Python", "SQL"]
        assert [c["nom"] for c in data["certifications"]] == [
            "Pending Cert",
            "IEEE Data Analytics",
        ]  # most recent first
        assert [p["event_title"] for p in data["participations"]] == [
            "New Workshop",
            "Old Workshop",
        ]  # most recent first
        # The manually posted rows are the newest, so they close the history;
        # the auto-recompute rows (one per activity mutation) precede them.
        history_scores = [s["score"] for s in data["score_history"]]
        assert history_scores[-2:] == [3.0, 6.5]
        assert len(history_scores) > 2
        assert data["current_score"] == 6.5

    async def test_bare_member_has_empty_sections(self, auth_client):
        member_id = await _create_member(auth_client)

        resp = await auth_client.get(f"{PROFILE_BASE}/{member_id}/profile")
        assert resp.status_code == 200
        data = resp.json()

        assert data["skills"] == []
        assert data["certifications"] == []
        assert data["participations"] == []
        # A brand-new member gets an automatic 0.0 score row (seniority +1.0
        # minus inactivity -1.0 = 0.0 for a 400-day-old adhesion).
        assert data["current_score"] == 0.0
        assert len(data["score_history"]) == 1

    async def test_unknown_member_404(self, auth_client):
        resp = await auth_client.get(f"{PROFILE_BASE}/{uuid.uuid4()}/profile")
        assert resp.status_code == 404

    async def test_requires_auth(self, client, db_session):
        resp = await client.get(f"{PROFILE_BASE}/{uuid.uuid4()}/profile")
        assert resp.status_code == 401


class TestMemberRecommendations:
    async def test_engaged_active_member_gets_nothing(self, auth_client):
        member_id = await _create_member(auth_client)
        await _add_cert(auth_client, member_id, "IEEE Data Analytics", True)
        for i in range(FEW_PARTICIPATIONS_THRESHOLD):
            ev = await _add_event(
                auth_client, f"Event {i}", date.today() - timedelta(days=i + 1)
            )
            await _participate(
                auth_client, member_id, ev, date.today() - timedelta(days=i + 1)
            )
        await _score_member(auth_client, member_id, 7.0, date.today())

        resp = await auth_client.get(
            f"{PROFILE_BASE}/{member_id}/recommendations"
        )
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_at_risk_member_gets_all_three_rules(self, auth_client):
        member_id = await _create_member(auth_client)
        # One past participation, no certification, low score.
        ev_past = await _add_event(
            auth_client, "Past Event", date.today() - timedelta(days=10)
        )
        await _participate(
            auth_client, member_id, ev_past, date.today() - timedelta(days=10)
        )
        await _score_member(auth_client, member_id, 2.5, date.today())

        # Upcoming events the officer could point the member at.
        upcoming = [
            await _add_event(
                auth_client,
                f"Future Event {i}",
                date.today() + timedelta(days=i + 1),
            )
            for i in range(2)
        ]

        resp = await auth_client.get(
            f"{PROFILE_BASE}/{member_id}/recommendations"
        )
        assert resp.status_code == 200
        recs = resp.json()
        types = [r["type"] for r in recs]

        assert types == ["certification", "events", "reactivation"]
        # Certification message is specialty-aware (Data Science is mapped).
        assert "IEEE Data Analytics certification" in recs[0]["message"]
        # Events message names the upcoming events.
        assert "Future Event 0" in recs[1]["message"]
        assert "Future Event 1" in recs[1]["message"]
        # Reactivation message cites the score and threshold.
        assert "2.5/10" in recs[2]["message"]

    async def test_only_events_rule_when_engaged_but_low_activity(
        self, auth_client
    ):
        member_id = await _create_member(auth_client)
        await _add_cert(auth_client, member_id, "IEEE Cert", True)
        ev = await _add_event(
            auth_client, "Solo Event", date.today() - timedelta(days=3)
        )
        await _participate(
            auth_client, member_id, ev, date.today() - timedelta(days=3)
        )
        await _score_member(auth_client, member_id, 8.0, date.today())

        recs = (
            await auth_client.get(
                f"{PROFILE_BASE}/{member_id}/recommendations"
            )
        ).json()
        assert [r["type"] for r in recs] == ["events"]

    async def test_events_rule_without_upcoming_events(self, auth_client):
        member_id = await _create_member(auth_client)
        # No events at all -> generic calendar message; the member's automatic
        # 0.0 score also puts them under the at-risk threshold.
        recs = (
            await auth_client.get(
                f"{PROFILE_BASE}/{member_id}/recommendations"
            )
        ).json()
        assert [r["type"] for r in recs] == ["certification", "events", "reactivation"]
        assert "events calendar" in recs[1]["message"]

    async def test_unknown_member_404(self, auth_client):
        resp = await auth_client.get(
            f"{PROFILE_BASE}/{uuid.uuid4()}/recommendations"
        )
        assert resp.status_code == 404

    async def test_requires_auth(self, client, db_session):
        resp = await client.get(f"{PROFILE_BASE}/{uuid.uuid4()}/recommendations")
        assert resp.status_code == 401


class TestBuildRecommendationsRules:
    """Unit tests of the pure rules (no DB)."""

    def _build(self, **overrides):
        facts = {
            "specialite": "Data Science",
            "has_validated_certification": True,
            "participation_count": 10,
            "current_score": 7.5,
            "upcoming_event_titles": ["Hackathon"],
        }
        facts.update(overrides)
        return build_recommendations(**facts)

    def test_engaged_active_member_gets_empty_list(self):
        assert self._build() == []

    def test_missing_certification_rule(self):
        recs = self._build(has_validated_certification=False)
        assert [r.type for r in recs] == ["certification"]
        assert "IEEE Data Analytics certification" in recs[0].message

    def test_missing_certification_unknown_specialty_is_generic(self):
        recs = self._build(
            has_validated_certification=False, specialite="Quantum Physics"
        )
        assert "Quantum Physics" in recs[0].message
        assert "IEEE Data Analytics" not in recs[0].message

    def test_few_participations_names_upcoming_events(self):
        titles = [f"Event {i}" for i in range(5)]
        recs = self._build(participation_count=1, upcoming_event_titles=titles)
        events = next(r for r in recs if r.type == "events")
        # Only the first UPCOMING_EVENTS_LIMIT titles are listed.
        assert f"Event {UPCOMING_EVENTS_LIMIT - 1}" in events.message
        assert f"Event {UPCOMING_EVENTS_LIMIT}" not in events.message
        assert "1 event(s)" in events.message

    def test_few_participations_without_upcoming_events(self):
        recs = self._build(participation_count=0, upcoming_event_titles=[])
        events = next(r for r in recs if r.type == "events")
        assert "events calendar" in events.message

    def test_reactivation_rule_for_low_score(self):
        recs = self._build(current_score=3.9)
        assert [r.type for r in recs] == ["reactivation"]
        assert "3.9/10" in recs[0].message

    def test_no_reactivation_at_threshold_boundary(self):
        # Score exactly 4.0 is NOT at risk (strict <).
        assert self._build(current_score=AT_RISK_THRESHOLD) == []

    def test_no_events_rule_at_threshold_boundary(self):
        # Exactly FEW_PARTICIPATIONS_THRESHOLD participations is enough.
        recs = self._build(participation_count=FEW_PARTICIPATIONS_THRESHOLD)
        assert all(r.type != "events" for r in recs)

    def test_none_score_skips_reactivation(self):
        recs = self._build(
            current_score=None,
            has_validated_certification=False,
            participation_count=0,
        )
        assert [r.type for r in recs] == ["certification", "events"]

    @pytest.mark.parametrize(
        "score",
        [0.0, 3.99],
    )
    def test_reactivation_lower_boundary_values(self, score):
        recs = self._build(current_score=score)
        assert [r.type for r in recs] == ["reactivation"]
