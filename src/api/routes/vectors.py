from uuid import UUID

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud import engagement_vector_crud, member_crud, participation_crud
from src.api.dependencies import get_db
from src.api.dependencies import require_officer
from src.api.models.engagement_vector import EngagementVector
from src.api.models.officer import Officer
from src.api.schemas.engagement_vector import EngagementVectorResponse, SegmentCount
from src.datascience_partie.scoring_v2 import (
    assign_segments,
    compute_vectors,
    fit_attrition_model,
)

router = APIRouter()


@router.get("/segments", response_model=list[SegmentCount])
async def get_segment_counts(db: AsyncSession = Depends(get_db)):
    """Member counts per engagement segment (dashboard chart)."""
    return await engagement_vector_crud.segment_counts(db)


@router.get("/", response_model=list[EngagementVectorResponse])
async def list_vectors(db: AsyncSession = Depends(get_db)):
    """Latest v2 vector row for every member."""
    return await engagement_vector_crud.get_latest_all(db)


@router.get("/{member_id}", response_model=EngagementVectorResponse)
async def get_member_vectors(member_id: UUID, db: AsyncSession = Depends(get_db)):
    row = await engagement_vector_crud.get_latest_for_member(db, member_id)
    if not row:
        raise HTTPException(status_code=404, detail="No engagement vectors for this member")
    return row


@router.post("/recompute", status_code=202)
async def recompute_vectors(db: AsyncSession = Depends(get_db), officer: Officer = Depends(require_officer)):
    """Recompute the v2 analytics cache from raw data (admin trigger).

    Runs the same offline pipeline as ``python -m src.datascience_partie.scoring_v2``
    but against the live database, and upserts one row per member.
    """
    from datetime import datetime

    members = await member_crud.get_multi(db, limit=10000)
    if not members:
        return {"updated": 0}

    now = datetime.now()
    members_df = pd.DataFrame([
        {"id": str(m.id), "date_adhesion": m.date_adhesion}
        for m in members
    ])
    parts = await participation_crud.get_multi(db, limit=100000)
    participations_df = pd.DataFrame(
        [
            {"member_id": str(p.member_id), "role": p.role, "date": p.date}
            for p in parts
        ],
        columns=["member_id", "role", "date"],  # keep schema when empty
    )

    certs_df = pd.DataFrame(columns=["member_id", "validee", "date_obtention"])
    apps_df = pd.DataFrame(columns=["member_id", "date_soumission"])

    vectors = compute_vectors(
        members_df, participations_df, certs_df, apps_df, ref_date=now,
    )
    vectors = assign_segments(vectors)
    _, vectors = fit_attrition_model(vectors, participations_df, ref_date=now)

    updated = 0
    for row in vectors.itertuples(index=False):
        obj = EngagementVector(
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
        )
        await engagement_vector_crud.upsert(db, obj_in=obj)
        updated += 1
    return {"updated": updated}
