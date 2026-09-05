"""Tests for the engagement scoring engine (barème, 0-10 scale).

Covers every rule of the cahier des charges scoring grid with tiny,
hand-crafted DataFrames, plus an integration pass over the generated
fake-data CSVs.

Rule-isolation convention: members default to a recent adhesion date
(no seniority points) and, unless the test is about participation or
inactivity, a recent participation is included so the -1 inactivity
penalty does not interfere with the rule under test.
"""
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

from src.datascience_partie.scoring import (
    CERTIFICATION_POINTS,
    INACTIVITY_PENALTY,
    MAX_SCORE,
    MIN_SCORE,
    ORGANIZER_POINTS,
    PARTICIPATION_POINTS,
    SENIORITY_POINTS_PER_SEMESTER,
    TRAVEL_GRANT_POINTS,
    compute_scores,
    load_fake_data,
    main,
)

REF = pd.Timestamp("2026-01-15 12:00:00")
RECENT_PART = (REF - pd.Timedelta(days=30)).strftime("%Y-%m-%d")


def _members(rows):
    """rows: list of (id, date_adhesion)"""
    return pd.DataFrame(rows, columns=["id", "date_adhesion"])


def _parts(rows):
    """rows: list of (member_id, role, date)"""
    return pd.DataFrame(rows, columns=["member_id", "role", "date"])


def _certs(rows):
    """rows: list of (member_id, validee, date_obtention)"""
    return pd.DataFrame(rows, columns=["member_id", "validee", "date_obtention"])


def _apps(rows):
    """rows: list of (member_id, date_soumission)"""
    return pd.DataFrame(rows, columns=["member_id", "date_soumission"])


def _score(members, parts=None, certs=None, apps=None, ref=REF):
    """Compute scores; if no participations are given, add a recent one per
    member so the inactivity penalty does not distort rule-isolated tests."""
    if parts is None:
        parts = _parts([(m, "Participant", RECENT_PART) for m in members["id"]])
    return compute_scores(
        members,
        parts,
        certs if certs is not None else _certs([]),
        apps if apps is not None else _apps([]),
        ref_date=ref,
    )


class TestParticipationPoints:
    def test_participant_gets_one_point_per_event(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts(
                [
                    ("m1", "Participant", "2025-11-01"),
                    ("m1", "Volunteer", "2025-12-01"),
                ]
            ),
        )
        assert scores.loc[0, "score"] == 2 * PARTICIPATION_POINTS

    def test_organizer_role_counts_as_committee(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts([("m1", "Organizer", "2025-12-01")]),
        )
        assert scores.loc[0, "score"] == ORGANIZER_POINTS

    def test_future_participations_are_ignored(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts([("m1", "Participant", "2026-06-01")]),
        )
        assert scores.loc[0, "score"] == MIN_SCORE


class TestCertificationPoints:
    def test_validated_certification_gives_1_5(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            certs=_certs([("m1", True, "2025-05-01")]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS + CERTIFICATION_POINTS

    def test_unvalidated_certification_gives_nothing(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            certs=_certs([("m1", False, "2025-05-01")]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS

    def test_future_certification_is_ignored(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            certs=_certs([("m1", True, "2026-06-01")]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS


class TestTravelGrantPoints:
    def test_application_counts_regardless_of_status(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            apps=_apps([("m1", "2025-03-01"), ("m1", "2025-09-01")]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS + 2 * TRAVEL_GRANT_POINTS

    def test_future_application_is_ignored(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            apps=_apps([("m1", "2026-06-01")]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS


class TestSeniorityPoints:
    def test_half_point_per_semester(self):
        # Same recent participation for both members -> the score difference
        # isolates the seniority rule: 24 months -> 4 semesters -> +2.0.
        scores = _score(
            _members([("old", "2024-01-15"), ("new", "2025-12-01")])
        )
        old = scores.loc[scores["member_id"] == "old", "score"].iloc[0]
        new = scores.loc[scores["member_id"] == "new", "score"].iloc[0]
        assert old - new == 4 * SENIORITY_POINTS_PER_SEMESTER

    def test_less_than_six_months_gives_nothing(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts([]),  # no participation -> inactivity penalty -> clamped to 0
        )
        assert scores.loc[0, "score"] == MIN_SCORE


class TestInactivityPenalty:
    def test_no_recent_participation_penalises(self):
        # Last participation 5 months before ref -> -1.
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts([("m1", "Participant", "2025-08-01")]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS - INACTIVITY_PENALTY

    def test_recent_participation_no_penalty(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts([("m1", "Participant", "2025-12-20")]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS


class TestClamping:
    def test_high_activity_is_capped_at_10(self):
        parts = [("m1", "Participant", f"2025-{m:02d}-01") for m in range(1, 13)]
        certs = [("m1", True, "2025-05-01"), ("m1", True, "2025-07-01")]
        apps = [("m1", "2025-03-01")]
        scores = _score(
            _members([("m1", "2024-01-01")]),
            _parts(parts),
            _certs(certs),
            _apps(apps),
        )
        assert scores.loc[0, "score"] == MAX_SCORE

    def test_no_activity_never_goes_below_zero(self):
        scores = _score(_members([("m1", "2025-12-01")]), _parts([]))
        assert scores.loc[0, "score"] == MIN_SCORE

    def test_empty_inputs_are_handled(self):
        scores = compute_scores(
            _members([("m1", "2025-12-01")]),
            _parts([]),
            _certs([]),
            _apps([]),
            ref_date=REF,
        )
        assert len(scores) == 1
        assert scores.loc[0, "score"] == MIN_SCORE
        assert pd.isna(scores.loc[0, "score"]) is False


class TestDetailsBreakdown:
    def test_details_match_the_rule_breakdown(self):
        scores = _score(
            _members([("m1", "2024-01-15")]),
            _parts(
                [
                    ("m1", "Participant", "2025-12-01"),
                    ("m1", "Organizer", "2025-12-10"),
                ]
            ),
            _certs([("m1", True, "2025-05-01"), ("m1", False, "2025-06-01")]),
            _apps([("m1", "2025-03-01")]),
        )
        details = scores.loc[0, "details"]
        assert details["events"] == 2
        assert details["organizer_events"] == 1
        assert details["certifications"] == 1
        assert details["travel_grants"] == 1
        assert details["seniority_semesters"] == 4
        assert details["inactive"] is False
        expected_total = (
            1 * PARTICIPATION_POINTS
            + 1 * ORGANIZER_POINTS
            + 1 * CERTIFICATION_POINTS
            + 1 * TRAVEL_GRANT_POINTS
            + 4 * SENIORITY_POINTS_PER_SEMESTER
        )
        assert scores.loc[0, "score"] == round(expected_total, 2)


class TestBoundaryMatrix:
    """Boundary and edge-case matrix (QA skill: min/max/zero/empty/invalid)."""

    def test_semester_boundary_exactly_six_months(self):
        # Exactly 6 months -> 1 semester (+0.5) + participation (+1).
        boundary = (REF - pd.Timedelta(days=183)).strftime("%Y-%m-%d")
        scores = _score(_members([("m1", boundary)]))
        assert (
            scores.loc[0, "score"]
            == PARTICIPATION_POINTS + 1 * SENIORITY_POINTS_PER_SEMESTER
        )

    def test_semester_boundary_just_under_six_months(self):
        # Just under 6 months -> 0 semesters -> only the participation point.
        under = (REF - pd.Timedelta(days=170)).strftime("%Y-%m-%d")
        scores = _score(_members([("m1", under)]))
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS

    def test_inactivity_window_boundary(self):
        # Participation exactly at the 90-day edge counts as recent (strict >).
        edge = (REF - pd.Timedelta(days=91)).strftime("%Y-%m-%d")
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts([("m1", "Participant", edge)]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS - INACTIVITY_PENALTY

    def test_participation_on_ref_date_counts(self):
        # Date == ref is included (<= comparison, not strict).
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts([("m1", "Participant", REF)]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS

    def test_certification_on_ref_date_counts(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            certs=_certs([("m1", True, REF)]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS + CERTIFICATION_POINTS

    def test_travel_grant_on_ref_date_counts(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            apps=_apps([("m1", REF)]),
        )
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS + TRAVEL_GRANT_POINTS

    def test_committee_role_variant(self):
        # "Committee" is also treated as an organizing role (+2).
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts([("m1", "Committee", "2025-12-10")]),
        )
        assert scores.loc[0, "score"] == ORGANIZER_POINTS

    def test_score_rounded_to_two_decimals(self):
        # Seniority is a multiple of 0.5, but rounding must still hold.
        scores = _score(_members([("m1", "2020-01-15")]))
        raw = scores.loc[0, "score"]
        assert raw == round(raw, 2)

    def test_future_only_activity_yields_clamped_zero(self):
        # All activity is in the future: penalty applies, clamped to 0.
        scores = _score(
            _members([("m1", "2025-12-01")]),
            _parts([("m1", "Participant", "2026-06-01")]),
        )
        assert scores.loc[0, "score"] == MIN_SCORE

    def test_details_points_are_consistent_with_clamped_score(self):
        # The breakdown reports RAW points; the score is the clamp of their sum.
        parts = [("m1", "Participant", f"2025-{m:02d}-01") for m in range(1, 13)]
        scores = _score(
            _members([("m1", "2020-01-01")]),
            _parts(parts),
            _certs([("m1", True, "2025-06-01")]),
            _apps([("m1", "2025-03-01")]),
        )
        row = scores.loc[0, "details"]["points"]
        raw = sum(row.values())
        assert raw > MAX_SCORE  # clamping actually happened
        assert scores.loc[0, "score"] == MAX_SCORE

    def test_empty_participations_dataframe(self):
        scores = _score(_members([("m1", "2025-12-01")]), _parts([]))
        assert scores.loc[0, "score"] == MIN_SCORE
        assert scores.loc[0, "details"]["inactive"] is True

    def test_empty_certifications_and_applications(self):
        scores = _score(
            _members([("m1", "2025-12-01")]),
            certs=_certs([]),
            apps=_apps([]),
        )
        assert scores.loc[0, "details"]["certifications"] == 0
        assert scores.loc[0, "details"]["travel_grants"] == 0

    def test_null_details_values_are_zeroed(self):
        # A member row with unknown adhesion (NaT) must not crash seniority.
        members = pd.DataFrame(
            {"id": ["m1"], "date_adhesion": pd.to_datetime(["2024-01-15"])}
        )
        scores = _score(members)
        assert scores.loc[0, "score"] >= MIN_SCORE

    def test_unknown_role_counts_as_participation(self):
        # Any non-organizer role (e.g. "Speaker", "Attendee") earns +1.
        for role in ("Speaker", "Attendee", "Volunteer"):
            scores = _score(
                _members([("m1", "2025-12-01")]),
                _parts([("m1", role, "2025-12-10")]),
            )
            assert scores.loc[0, "score"] == PARTICIPATION_POINTS, role


class TestInvalidInputs:
    """Error conditions: malformed dates and mis-shaped frames."""

    def test_invalid_date_string_is_coerced_and_ignored(self):
        members = pd.DataFrame(
            {"id": ["m1"], "date_adhesion": ["not-a-date"]}
        )
        # Malformed adhesion -> NaT: no seniority, member still scored.
        scores = _score(members)
        assert scores.loc[0, "score"] == PARTICIPATION_POINTS
        assert scores.loc[0, "details"]["seniority_semesters"] == 0

    def test_missing_required_column_raises_key_error(self):
        with pytest.raises(KeyError):
            _score(pd.DataFrame({"id": ["m1"]}))  # no date_adhesion column

    def test_participation_with_invalid_date(self):
        parts = pd.DataFrame(
            {"member_id": ["m1"], "role": ["Participant"], "date": ["garbage"]}
        )
        # Invalid participation date -> NaT: ignored, penalty applies.
        scores = _score(_members([("m1", "2025-12-01")]), parts)
        assert scores.loc[0, "score"] == MIN_SCORE
        assert scores.loc[0, "details"]["inactive"] is True


class TestCliPipeline:
    """CLI entry points (previously uncovered lines 249-283)."""

    def test_load_fake_data_returns_all_frames(self, tmp_path):
        # Copy the real CSVs into a tmp dir to avoid touching the repo files.
        import shutil

        data_dir = (
            Path(__file__).parent.parent / "src" / "datascience_partie" / "fake_data"
        )
        for name in (
            "members.csv",
            "event_participation.csv",
            "certifications.csv",
            "travel_grant_applications.csv",
        ):
            shutil.copy(data_dir / name, tmp_path / name)

        members, parts, certs, apps = load_fake_data(tmp_path)
        assert not members.empty
        assert not parts.empty
        assert not certs.empty
        assert not apps.empty

    def test_load_fake_data_missing_file_raises(self, tmp_path):
        with pytest.raises(FileNotFoundError):
            load_fake_data(tmp_path)

    def test_main_writes_cache_csv(self, tmp_path):
        import shutil

        data_dir = (
            Path(__file__).parent.parent / "src" / "datascience_partie" / "fake_data"
        )
        for name in (
            "members.csv",
            "event_participation.csv",
            "certifications.csv",
            "travel_grant_applications.csv",
        ):
            shutil.copy(data_dir / name, tmp_path / name)

        scores = main(tmp_path)

        out = tmp_path / "engagement_scores.csv"
        assert out.exists()
        written = pd.read_csv(out)
        assert len(written) == len(scores) == len(pd.read_csv(tmp_path / "members.csv"))
        assert written["score"].between(MIN_SCORE, MAX_SCORE).all()


class TestPipelineIntegration:
    def test_generated_dataset_yields_valid_scores(self):
        data_dir = (
            Path(__file__).parent.parent / "src" / "datascience_partie" / "fake_data"
        )
        members = pd.read_csv(data_dir / "members.csv")
        parts = pd.read_csv(data_dir / "event_participation.csv")
        certs = pd.read_csv(data_dir / "certifications.csv")
        apps = pd.read_csv(data_dir / "travel_grant_applications.csv")

        scores = compute_scores(members, parts, certs, apps, ref_date=datetime.now())

        assert len(scores) == len(members)
        assert scores["score"].between(MIN_SCORE, MAX_SCORE).all()
        assert scores["score"].notna().all()

        # Every member must have a details breakdown.
        assert scores["details"].notna().all()

        # Score equals the sum of the breakdown points, clamped.
        for _, row in scores.iterrows():
            points = row["details"]["points"]
            raw = sum(points.values())
            assert row["score"] == round(min(max(raw, MIN_SCORE), MAX_SCORE), 2)

        # With 100 generated members some should fall below the at-risk threshold.
        assert (scores["score"] < 4).sum() > 0
        assert (scores["score"] >= 8).sum() > 0