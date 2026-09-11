"""Recompute the v2 engagement-vector cache from the live database.

Shared by the ``POST /engagement-vectors/recompute`` admin endpoint and by
``init_db`` (which populates the cache on deploy so member profiles show
the radar / segment / attrition widgets without any manual step).

Reads *all* raw activity tables (members, participations, certifications,
travel-grant applications, skills, member-skill links) — the earlier
inline endpoint implementation built empty certifications/skills frames,
which silently zeroed ``v_learning`` for every member.
"""

from datetime import datetime

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud import engagement_vector_crud
from src.api.models import (
    Certification,
    EngagementVector,
    EventParticipation,
    Member,
    MemberSkill,
    Skill,
    TravelGrantApplication,
)
from src.datascience_partie.scoring_v2 import (
    assign_segments,
    compute_vectors,
    fit_attrition_model,
)


async def recompute_vector_cache(db: AsyncSession) -> int:
    """Rebuild the engagement_vectors cache for every member. Returns the
    number of rows upserted (0 when the branch has no members yet)."""
    member_rows = (await db.execute(select(Member.id, Member.date_adhesion))).all()
    if not member_rows:
        return 0

    now = datetime.now()

    members_df = pd.DataFrame(
        [{"id": str(r.id), "date_adhesion": r.date_adhesion} for r in member_rows],
        columns=["id", "date_adhesion"],
    )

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

    skill_rows = (await db.execute(select(Skill.id))).all()
    skills_df = pd.DataFrame([{"id": int(r.id)} for r in skill_rows], columns=["id"])

    ms_rows = (await db.execute(select(MemberSkill.member_id, MemberSkill.skill_id))).all()
    member_skill_df = pd.DataFrame(
        [{"member_id": str(r.member_id), "skill_id": int(r.skill_id)} for r in ms_rows],
        columns=["member_id", "skill_id"],
    )

    vectors = compute_vectors(
        members_df,
        participations_df,
        certifications_df,
        applications_df,
        skills=skills_df,
        member_skill=member_skill_df,
        ref_date=now,
    )
    vectors = assign_segments(vectors)
    _, vectors = fit_attrition_model(vectors, participations_df, ref_date=now)

    for row in vectors.itertuples(index=False):
        await engagement_vector_crud.upsert(
            db,
            obj_in=EngagementVector(
                member_id=row.member_id,
                date_calcul=now,
                v_activity=row.v_activity,
                v_contribution=row.v_contribution,
                v_learning=row.v_learning,
                v_consistency=row.v_consistency,
                v_tenure=row.v_tenure,
                penalty=row.penalty,
                composite=row.composite,
                segment=row.segment,
                risk_pct=row.risk_pct,
            ),
        )
    return len(vectors)


async def populate_vector_cache_if_empty(db: AsyncSession) -> bool:
    """Populate the engagement_vectors cache when the table is empty.

    Called by ``init_db`` on every deploy. Idempotent: when rows already
    exist the (potentially expensive) recompute is skipped — a manual
    ``POST /engagement-vectors/recompute`` remains the way to refresh.
    Returns True when rows were actually written (False when the cache
    was already populated or the branch has no members yet).
    """
    existing = (
        await db.execute(select(func.count()).select_from(EngagementVector))
    ).scalar_one()
    if existing > 0:
        return False
    return await recompute_vector_cache(db) > 0
