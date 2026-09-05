import uuid
from datetime import datetime

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.crud import engagement_crud
from src.api.models import (
    Member,
    EventParticipation,
    Certification,
    TravelGrantApplication,
    EngagementScore,
)
from src.api.schemas.engagement import (
    EngagementCreate,
    EngagementUpdate,
    EngagementResponse,
)
from src.datascience_partie.scoring import compute_scores

router = APIRouter()


@router.get("/", response_model=list[EngagementResponse])
async def list_scores(
    skip: int = 0,
    limit: int = 100,
    db: AsyncSession = Depends(get_db),
):
    return await engagement_crud.get_multi(db, skip=skip, limit=limit)


@router.post("/members/{member_id}", response_model=EngagementResponse, status_code=201)
async def create_score(
    member_id: uuid.UUID,
    score_in: EngagementCreate,
    db: AsyncSession = Depends(get_db),
):
    return await engagement_crud.create(db, member_id=str(member_id), obj_in=score_in)


@router.get("/members/{member_id}", response_model=EngagementResponse)
async def get_member_score(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    score = await engagement_crud.get_by_member(db, member_id=str(member_id))
    if not score:
        raise HTTPException(status_code=404, detail="No engagement score found")
    return score


@router.put("/members/{member_id}", response_model=EngagementResponse)
async def update_score(
    member_id: uuid.UUID,
    score_in: EngagementUpdate,
    db: AsyncSession = Depends(get_db),
):
    score = await engagement_crud.get_by_member(db, member_id=str(member_id))
    if not score:
        raise HTTPException(status_code=404, detail="No engagement score found")
    return await engagement_crud.update(db, db_obj=score, obj_in=score_in)


async def _recalculate(db: AsyncSession, member_id: str | None = None) -> int:
    """Recompute engagement scores from the current database state.

    Runs the official barème (src/datascience_partie/scoring.py) over the
    raw data and appends a new EngagementScore row per member, preserving
    the score history (ADR-0002). Returns the number of scores written.
    """
    now = datetime.now()

    member_rows = (await db.execute(select(Member.id, Member.date_adhesion))).all()
    members_df = pd.DataFrame(
        [{"id": str(r.id), "date_adhesion": r.date_adhesion} for r in member_rows],
        columns=["id", "date_adhesion"],
    )

    if member_id is not None:
        members_df = members_df[members_df["id"] == member_id]
        if members_df.empty:
            raise HTTPException(status_code=404, detail="Member not found")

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


@router.post("/recalculate")
async def recalculate_all_scores(db: AsyncSession = Depends(get_db)):
    """Recompute the engagement score of every member from the raw data."""
    count = await _recalculate(db)
    return {"recalculated": count}


@router.post("/recalculate/{member_id}")
async def recalculate_member_score(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Recompute the engagement score of a single member."""
    count = await _recalculate(db, member_id=str(member_id))
    return {"recalculated": count}
