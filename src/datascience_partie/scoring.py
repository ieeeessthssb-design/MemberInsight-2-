"""Engagement scoring engine -- barème of the cahier des charges (0-10 scale).

Score rules (docs/cahier_de_charge.md section 4):

    +1.0   per IEEE event participated in (role != Organizer)
    +2.0   per event as a member of the organizing committee (role == Organizer)
    +1.5   per validated IEEE certification
    +1.0   per Travel Grant application submitted (any status)
    +0.5   per semester of seniority in the branch (since date_adhesion)
    -1.0   if no participation in any activity over the last 3 months

The final score is clamped to [0, 10] and rounded to 2 decimals. Only events,
certifications and applications dated on or before the reference date count.

Per ADR-0002 the pipeline computes scores from the raw data and writes the
result (the "cache") to engagement_scores.csv / PostgreSQL. The API only reads
this cache; it never recomputes scores on the fly.

Usage:
    python -m src.datascience_partie.scoring
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

# Barème constants.
PARTICIPATION_POINTS = 1.0
ORGANIZER_POINTS = 2.0
CERTIFICATION_POINTS = 1.5
TRAVEL_GRANT_POINTS = 1.0
SENIORITY_POINTS_PER_SEMESTER = 0.5
INACTIVITY_PENALTY = 1.0
INACTIVITY_WINDOW_DAYS = 90

MIN_SCORE = 0.0
MAX_SCORE = 10.0

# Roles treated as "membre du comité d'organisation" (+2 pts).
ORGANIZER_ROLES = {"Organizer", "Committee"}

FAKE_DATA_DIR = Path(__file__).parent / "fake_data"


def _as_timestamp(value) -> pd.Timestamp:
    return pd.Timestamp(value)


def compute_scores(
    members: pd.DataFrame,
    participations: pd.DataFrame,
    certifications: pd.DataFrame,
    applications: pd.DataFrame,
    ref_date=None,
) -> pd.DataFrame:
    """Compute the 0-10 engagement score for every member.

    Parameters
    ----------
    members : DataFrame with columns ``id``, ``date_adhesion``.
    participations : DataFrame with columns ``member_id``, ``role``, ``date``.
    certifications : DataFrame with columns ``member_id``, ``validee``,
        ``date_obtention``.
    applications : DataFrame with columns ``member_id``, ``date_soumission``.
    ref_date : evaluation date (default: now). Rows dated after the
        reference *date* are ignored (time-of-day is not considered).

    Returns
    -------
    DataFrame with columns ``member_id``, ``score``, ``date_calcul``, ``details``
    (one row per member, sorted by member_id).
    """
    ref = _as_timestamp(ref_date or datetime.now())
    # "Dated on or before the reference date" is a *date* comparison: a
    # participation logged today at 10:00 must count even if the score is
    # recomputed at 08:00. Compare against the end of the reference day.
    ref_cmp = ref.normalize() + pd.Timedelta(days=1) - pd.Timedelta(microseconds=1)
    window_start = ref_cmp - pd.Timedelta(days=INACTIVITY_WINDOW_DAYS)

    members = members.copy()
    # errors="coerce": malformed dates become NaT and are ignored by the
    # comparisons below instead of crashing the whole pipeline.
    members["date_adhesion"] = pd.to_datetime(
        members["date_adhesion"], errors="coerce"
    )

    if members.empty:
        return pd.DataFrame(columns=["member_id", "score", "date_calcul", "details"])

    # Participation points (+1 per event, +2 as organizer).
    parts = participations.copy()
    parts["date"] = pd.to_datetime(parts["date"], errors="coerce")
    past_parts = parts[parts["date"] <= ref_cmp]
    if past_parts.empty:
        part_points = pd.DataFrame(
            {"member_id": pd.Series(dtype=str), "points": pd.Series(dtype=float)}
        )
    else:
        past_parts = past_parts.assign(
            row_points=np.where(
                past_parts["role"].isin(ORGANIZER_ROLES),
                ORGANIZER_POINTS,
                PARTICIPATION_POINTS,
            )
        )
        part_points = (
            past_parts.groupby("member_id")["row_points"]
            .sum()
            .rename("points")
            .reset_index()
        )

    # Certification points (+1.5 per validated certification).
    certs = certifications.copy()
    certs["date_obtention"] = pd.to_datetime(
        certs["date_obtention"], errors="coerce"
    )
    validated = certs[
        (certs["validee"] == True)  # noqa: E712
        & (certs["date_obtention"] <= ref_cmp)
    ]
    if validated.empty:
        cert_points = pd.DataFrame(
            {"member_id": pd.Series(dtype=str), "points": pd.Series(dtype=float)}
        )
        cert_counts = pd.DataFrame(
            {"member_id": pd.Series(dtype=str), "count": pd.Series(dtype=int)}
        )
    else:
        cert_points = (
            validated.groupby("member_id")
            .size()
            .mul(CERTIFICATION_POINTS)
            .rename("points")
            .reset_index()
        )
        cert_counts = (
            validated.groupby("member_id").size().rename("count").reset_index()
        )

    # Travel Grant points (+1 per application, any status).
    apps = applications.copy()
    apps["date_soumission"] = pd.to_datetime(
        apps["date_soumission"], errors="coerce"
    )
    past_apps = apps[apps["date_soumission"] <= ref_cmp]
    if past_apps.empty:
        app_points = pd.DataFrame(
            {"member_id": pd.Series(dtype=str), "points": pd.Series(dtype=float)}
        )
    else:
        app_points = (
            past_apps.groupby("member_id")
            .size()
            .mul(TRAVEL_GRANT_POINTS)
            .rename("points")
            .reset_index()
        )

    # Seniority points (+0.5 per semester since date_adhesion).
    months_since = (
        (ref - members["date_adhesion"]).dt.days / 30.44
    ).clip(lower=0)
    semesters = np.floor(months_since / 6.0)
    # NaT adhesion (malformed input) -> NaN seniority -> treated as 0.
    seniority_points = (semesters * SENIORITY_POINTS_PER_SEMESTER).fillna(0.0)

    # Inactivity penalty (-1 if no participation in the last 3 months).
    if past_parts.empty:
        recent_by_member = set()
    else:
        recent_by_member = set(
            past_parts[past_parts["date"] > window_start]["member_id"]
        )
    inactive = ~members["id"].isin(recent_by_member)
    inactivity_penalty = inactive.astype(float) * INACTIVITY_PENALTY

    # Merge everything per member.
    df = pd.DataFrame({"member_id": members["id"]})
    df["date_adhesion"] = members["date_adhesion"]

    df = df.merge(part_points, on="member_id", how="left")
    df = df.merge(cert_points, on="member_id", how="left")
    df = df.merge(app_points, on="member_id", how="left")

    df["participation"] = df["points_x"].fillna(0.0)
    df["certifications"] = df["points_y"].fillna(0.0)
    df["travel_grants"] = df["points"].fillna(0.0)

    df["seniority"] = seniority_points.reset_index(drop=True)
    df["inactivity"] = inactivity_penalty.reset_index(drop=True)

    total = (
        df["participation"]
        + df["certifications"]
        + df["travel_grants"]
        + df["seniority"]
        - df["inactivity"]
    )
    df["score"] = total.clip(MIN_SCORE, MAX_SCORE).round(2)

    # Counts for the details breakdown.
    event_count = (
        past_parts.groupby("member_id").size() if not past_parts.empty else None
    )
    organizer_count = (
        past_parts[past_parts["role"].isin(ORGANIZER_ROLES)].groupby("member_id").size()
        if not past_parts.empty
        else None
    )

    def _details(row) -> dict:
        member_id = row["member_id"]
        return {
            "events": (
                int(event_count.get(member_id, 0))
                if event_count is not None
                else 0
            ),
            "organizer_events": (
                int(organizer_count.get(member_id, 0))
                if organizer_count is not None
                else 0
            ),
            "certifications": int(
                cert_counts.loc[cert_counts["member_id"] == member_id, "count"].sum()
            )
            if not cert_counts.empty
            else 0,
            "travel_grants": (
                int(app_points.loc[app_points["member_id"] == member_id, "points"].sum())
                if not app_points.empty
                else 0
            ),
            "seniority_semesters": int(
                row["seniority"] / SENIORITY_POINTS_PER_SEMESTER
            ),
            "inactive": bool(row["inactivity"] > 0),
            "points": {
                "participation": round(float(row["participation"]), 2),
                "certifications": round(float(row["certifications"]), 2),
                "travel_grants": round(float(row["travel_grants"]), 2),
                "seniority": round(float(row["seniority"]), 2),
                "inactivity": -round(float(row["inactivity"]), 2),
            },
        }

    df["details"] = df.apply(_details, axis=1)
    df["date_calcul"] = ref

    result = df[["member_id", "score", "date_calcul", "details"]].copy()
    return result.sort_values("member_id").reset_index(drop=True)


def load_fake_data(data_dir: Path | str | None = None) -> tuple[pd.DataFrame, ...]:
    """Load the raw fake-data CSVs used by the pipeline."""
    data_dir = Path(data_dir) if data_dir else FAKE_DATA_DIR
    members = pd.read_csv(data_dir / "members.csv")
    participations = pd.read_csv(data_dir / "event_participation.csv")
    certifications = pd.read_csv(data_dir / "certifications.csv")
    applications = pd.read_csv(data_dir / "travel_grant_applications.csv")
    return members, participations, certifications, applications


def main(data_dir: Path | str | None = None) -> pd.DataFrame:
    """CLI entry point: compute scores from the CSVs and write the cache.

    Returns the computed scores DataFrame (already written to CSV).
    """
    data_dir = Path(data_dir) if data_dir else FAKE_DATA_DIR
    members, participations, certifications, applications = load_fake_data(data_dir)

    scores = compute_scores(
        members,
        participations,
        certifications,
        applications,
        ref_date=datetime.now(),
    )
    out_path = data_dir / "engagement_scores.csv"
    scores.to_csv(out_path, index=False)

    print(f"Engagement scores written to {out_path}")
    print(f"  members      : {len(scores)}")
    print(f"  score min/max: {scores['score'].min()} / {scores['score'].max()}")
    print(f"  score mean   : {scores['score'].mean():.2f}")
    print(
        "  at-risk (<4) : "
        f"{(scores['score'] < 4).sum()} members"
    )
    return scores


if __name__ == "__main__":
    main()