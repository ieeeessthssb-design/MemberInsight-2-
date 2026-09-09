"""Engagement-score maintenance.

The official barème (``src/datascience_partie/scoring.py``) is a derived
cache (ADR-0002): the API normally only reads it. But activity mutations —
creating a member, enrolling them in an event, granting a certification or a
Travel Grant — must refresh the cache immediately, otherwise a new member's
score stays 0.0/None until someone clicks the manual "recalculate" button.

This module exposes the single recompute routine shared by:
- the manual endpoints ``POST /engagement-scores/recalculate[/{id}]``
- the automatic hooks inside the members / participations / certifications /
  travel-grants routes.
"""
import uuid
from datetime import datetime

import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.models import (
    Certification,
    EngagementScore,
    EventParticipation,
    Member,
    TravelGrantApplication,
)
from src.datascience_partie.scoring import compute_scores


async def recompute_scores(db: AsyncSession, member_id: str | None = None) -> int:
    """Recompute engagement scores from the current database state.

    Runs the official barème (src/datascience_partie/scoring.py) over the
    raw data and appends a new EngagementScore row per member, preserving
    the score history (ADR-0002). When ``member_id`` is given, only that
    member is recomputed (one history row). Returns the number of scores
    written.
    """
    # utcnow() matches engagement_crud so "latest row wins" ordering is
    # consistent across the auto hooks and the manual score CRUD endpoints.
    now = datetime.utcnow()

    member_rows = (await db.execute(select(Member.id, Member.date_adhesion))).all()
    members_df = pd.DataFrame(
        [{"id": str(r.id), "date_adhesion": r.date_adhesion} for r in member_rows],
        columns=["id", "date_adhesion"],
    )

    if member_id is not None:
        members_df = members_df[members_df["id"] == member_id]
        if members_df.empty:
            raise ValueError("Member not found")

    parts_rows = (
        await db.execute(
            select(
                EventParticipation.member_id,
                EventParticipation.role,
                EventParticipation.date,
            )
        )
    ).all()
    participations_df = pd.DataFrame(
        [
            {"member_id": str(r.member_id), "role": r.role, "date": r.date}
            for r in parts_rows
        ],
        columns=["member_id", "role", "date"],
    )

    cert_rows = (
        await db.execute(
            select(
                Certification.member_id,
                Certification.validee,
                Certification.date_obtention,
            )
        )
    ).all()
    certifications_df = pd.DataFrame(
        [
            {
                "member_id": str(r.member_id),
                "validee": bool(r.validee),
                "date_obtention": r.date_obtention,
            }
            for r in cert_rows
        ],
        columns=["member_id", "validee", "date_obtention"],
    )

    app_rows = (
        await db.execute(
            select(
                TravelGrantApplication.member_id,
                TravelGrantApplication.date_soumission,
            )
        )
    ).all()
    applications_df = pd.DataFrame(
        [
            {"member_id": str(r.member_id), "date_soumission": r.date_soumission}
            for r in app_rows
        ],
        columns=["member_id", "date_soumission"],
    )

    scores = compute_scores(
        members_df,
        participations_df,
        certifications_df,
        applications_df,
        ref_date=now,
    )

    for _, row in scores.iterrows():
        db.add(
            EngagementScore(
                member_id=uuid.UUID(row["member_id"]),
                score=float(row["score"]),
                date_calcul=row["date_calcul"].to_pydatetime(),
                details=row["details"],
            )
        )
    await db.commit()
    return len(scores)


async def refresh_member_score(db: AsyncSession, member_id: str | uuid.UUID) -> None:
    """Recompute one member's score cache row after an activity mutation.

    Swallows "member gone" races (e.g. a participation deleted together with
    its member) so the mutation itself still succeeds; the pending mutation is
    committed by the request's ``get_db`` lifecycle.
    """
    try:
        await recompute_scores(db, member_id=str(member_id))
    except ValueError:
        pass