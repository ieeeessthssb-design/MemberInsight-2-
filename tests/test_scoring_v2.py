"""Unit tests for the v2 engagement analytics engine (scoring_v2.py).

Deterministic cases: each vector's response to controlled inputs, segment
assignment stability, and the attrition model's ability to separate the
obviously-dormant from the obviously-active.
"""
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from src.datascience_partie.scoring_v2 import (
    ACTIVITY_TARGET,
    INACTIVITY_PENALTY_MAX,
    KMEANS_SEED,
    SEGMENT_NAMES,
    TENURE_SEMESTERS_FULL,
    VECTOR_COLS,
    VECTOR_WEIGHTS,
    _auc,
    _kmeans,
    assign_segments,
    compute_vectors,
    fit_attrition_model,
    run_pipeline,
)

REF = pd.Timestamp("2026-09-07")


def _members(n=5, months_ago=12):
    return pd.DataFrame({
        "id": [f"m{i}" for i in range(n)],
        "date_adhesion": [REF - pd.Timedelta(days=30.44 * months_ago)] * n,
    })


def _parts(rows):
    return pd.DataFrame(rows, columns=["member_id", "role", "date"])


# ── V1 activity ─────────────────────────────────────────────────────────────
class TestActivityVector:
    def test_recent_event_beats_old_event(self):
        """Same event count — the recent one must score strictly higher."""
        members = _members(2)
        parts = _parts([
            ("m0", "Participant", REF - timedelta(days=10)),
            ("m1", "Participant", REF - timedelta(days=400)),
        ])
        v = compute_vectors(members, parts, pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v.loc[v.member_id == "m0", "v_activity"].iloc[0] > v.loc[v.member_id == "m1", "v_activity"].iloc[0]

    def test_zero_participation_scores_zero(self):
        members = _members(1)
        v = compute_vectors(members, _parts([]), pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v["v_activity"].iloc[0] == 0.0

    def test_saturates_at_target(self):
        members = _members(1)
        many = _parts([("m0", "Participant", REF - timedelta(days=5))] * 20)
        v = compute_vectors(members, many, pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v["v_activity"].iloc[0] == 10.0  # 20 recent >> ACTIVITY_TARGET

    def test_future_events_ignored(self):
        members = _members(1)
        parts = _parts([("m0", "Participant", REF + timedelta(days=30))])
        v = compute_vectors(members, parts, pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v["v_activity"].iloc[0] == 0.0


# ── V2 contribution ────────────────────────────────────────────────────────
class TestContributionVector:
    def test_organizer_outweighs_participant(self):
        members = _members(2)
        day = REF - timedelta(days=30)
        parts = _parts([
            ("m0", "Organizer", day),
            ("m1", "Participant", day),
        ])
        v = compute_vectors(members, parts, pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v.loc[v.member_id == "m0", "v_contribution"].iloc[0] > v.loc[v.member_id == "m1", "v_contribution"].iloc[0]

    def test_old_contributions_do_not_count(self):
        """Contribution is a last-365-days measure."""
        members = _members(1)
        parts = _parts([("m0", "Organizer", REF - timedelta(days=400))])
        v = compute_vectors(members, parts, pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v["v_contribution"].iloc[0] == 0.0


# ── V3 learning ────────────────────────────────────────────────────────────
class TestLearningVector:
    def test_validated_cert_counts_unvalidated_does_not(self):
        members = _members(2)
        certs = pd.DataFrame({
            "member_id": ["m0", "m1"],
            "validee": [True, False],
            "date_obtention": [REF - timedelta(days=10)] * 2,
        })
        v = compute_vectors(members, _parts([]), certs,
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v.loc[v.member_id == "m0", "v_learning"].iloc[0] > v.loc[v.member_id == "m1", "v_learning"].iloc[0]

    def test_skill_breadth_raises_learning(self):
        members = _members(2)
        skills = pd.DataFrame({"id": [1, 2, 3, 4], "nom": ["a", "b", "c", "d"]})
        ms = pd.DataFrame({"member_id": ["m0", "m0", "m1", "m1"], "skill_id": [1, 2, 1, 1]})
        v = compute_vectors(members, _parts([]), pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), skills=skills,
                            member_skill=ms, ref_date=REF)
        assert v.loc[v.member_id == "m0", "v_learning"].iloc[0] > v.loc[v.member_id == "m1", "v_learning"].iloc[0]


# ── V4 consistency ─────────────────────────────────────────────────────────
class TestConsistencyVector:
    def test_regular_beats_burst(self):
        """One event/month for 4 months > 4 events in a single month."""
        members = _members(2)
        regular = _parts([
            ("m0", "Participant", REF - timedelta(days=30 * k)) for k in range(1, 5)
        ])
        burst_day = REF - timedelta(days=45)
        burst = _parts([("m1", "Participant", burst_day)] * 4)
        v = compute_vectors(members, regular + burst if False else pd.concat([regular, burst]),
                            pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v.loc[v.member_id == "m0", "v_consistency"].iloc[0] > v.loc[v.member_id == "m1", "v_consistency"].iloc[0]

    def test_momentum_rewards_recent_activity(self):
        members = _members(2)
        old_only = _parts([("m0", "Participant", REF - timedelta(days=120))])
        rising = _parts([
            ("m1", "Participant", REF - timedelta(days=120)),
            ("m1", "Participant", REF - timedelta(days=10)),
        ])
        v = compute_vectors(members, pd.concat([old_only, rising]),
                            pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v.loc[v.member_id == "m1", "v_consistency"].iloc[0] > v.loc[v.member_id == "m0", "v_consistency"].iloc[0]


# ── V5 tenure + penalty ────────────────────────────────────────────────────
class TestTenureAndPenalty:
    def test_tenure_capped(self):
        members = _members(1, months_ago=120)  # 10 years
        v = compute_vectors(members, _parts([]), pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        assert v["v_tenure"].iloc[0] == pytest.approx(10.0)  # 20 semesters > 8 → capped

    def test_penalty_graded_not_binary(self):
        """90 days inactive < 400 days inactive < never active."""
        members = _members(3, months_ago=24)
        parts = _parts([
            ("m0", "Participant", REF - timedelta(days=30)),   # recent → tiny penalty
            ("m1", "Participant", REF - timedelta(days=90)),   # at the horizon edge
        ])
        v = compute_vectors(members, parts, pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        p = {row.member_id: row.penalty for row in v.itertuples()}
        assert INACTIVITY_PENALTY_MAX >= p["m1"] > p["m0"] > 0
        assert p["m2"] == INACTIVITY_PENALTY_MAX  # never participated → max penalty

    def test_composite_within_bounds_and_weighted(self):
        members = _members(1)
        v = compute_vectors(members, _parts([]), pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        row = v.iloc[0]
        expected = sum(VECTOR_WEIGHTS[c] * row[c] for c in VECTOR_COLS) - row["penalty"]
        assert row["composite"] == pytest.approx(max(0.0, min(10.0, expected)), abs=0.02)


# ── Segments ───────────────────────────────────────────────────────────────
class TestSegments:
    def test_all_four_segments_named(self):
        v, _ = run_pipeline()
        assert set(v["segment"].unique()).issubset(set(SEGMENT_NAMES))
        assert v["segment"].nunique() == 4

    def test_deterministic_across_runs(self):
        v1, _ = run_pipeline()
        v2, _ = run_pipeline()
        assert (v1["segment"] == v2["segment"]).all()
        assert (v1["risk_pct"] == v2["risk_pct"]).all()

    def test_tiny_frame_falls_back(self):
        members = _members(2)
        v = compute_vectors(members, _parts([]), pd.DataFrame(columns=["member_id", "validee", "date_obtention"]),
                            pd.DataFrame(columns=["member_id", "date_soumission"]), ref_date=REF)
        out = assign_segments(v)
        assert (out["segment"] == "Regulars").all()

    def test_leaders_have_high_activity(self):
        v, _ = run_pipeline()
        leaders = v[v["segment"] == "Leaders"]
        regulars = v[v["segment"] == "Regulars"]
        assert leaders["v_activity"].mean() > regulars["v_activity"].mean()


# ── Attrition model ────────────────────────────────────────────────────────
class TestAttritionModel:
    def test_dormant_members_get_higher_risk(self):
        """Risk must track the model's own target: no participation in the
        last 90 days => higher predicted risk."""
        from src.datascience_partie.scoring_v2 import load_fake_data

        members, parts, *_ = load_fake_data()
        parts = parts.copy()
        parts["date"] = pd.to_datetime(parts["date"])
        recent = set(parts[parts["date"] > REF - pd.Timedelta(days=90)]["member_id"])

        v, _ = run_pipeline()
        v = v.set_index("member_id")
        is_dormant = pd.Series([mid not in recent for mid in v.index], index=v.index)

        assert v.loc[is_dormant, "risk_pct"].mean() > v.loc[~is_dormant, "risk_pct"].mean()

    def test_risk_is_probability(self):
        v, _ = run_pipeline()
        assert v["risk_pct"].between(0, 100).all()

    def test_auc_helper_handles_ties_and_degenerate(self):
        assert _auc(np.array([1, 0]), np.array([0.9, 0.1])) == 1.0
        assert _auc(np.array([1, 0]), np.array([0.5, 0.5])) == 0.5
        assert _auc(np.array([1, 1]), np.array([0.9, 0.1])) == 0.5  # no negatives

    def test_model_reports_auc(self):
        _, model = run_pipeline()
        assert 0.0 <= model["auc_train"] <= 1.0
        assert model["n_positive"] > 0


# ── k-means primitive ──────────────────────────────────────────────────────
class TestKmeans:
    def test_two_well_separated_clusters(self):
        rng = np.random.RandomState(0)
        X = np.vstack([rng.normal(0, 0.1, (20, 2)), rng.normal(10, 0.1, (20, 2))])
        labels, _ = _kmeans(X, 2)
        assert len(set(labels[:20])) == 1
        assert len(set(labels[20:])) == 1
        assert labels[0] != labels[20]
