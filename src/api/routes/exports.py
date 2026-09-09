"""CSV export for members: GET /members/export (Phase E)."""

import csv
import io
from datetime import date
import uuid

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import and_, func, select
from sqlalchemy.exc import NoResultFound
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.crud import member_crud, skill_crud
from src.api.dependencies import get_db
from src.api.models import (
    EngagementScore,
    Event,
    EventParticipation,
    Member,
    MemberSkill,
    Skill,
)
from src.api.schemas.member import ExtendedMemberQuery, MemberExportRow


router = APIRouter()


@router.post("/export", response_class=StreamingResponse)
async def export_members(
    filters: ExtendedMemberQuery,
    db: AsyncSession = Depends(get_db),
):
    """Export members as a CSV with optional filters.

    ``filters`` is a JSON body with the same combinable fields used by
    ``GET /members/`` (``annee``, ``specialite``, ``search``, ``status``,
    ``skills``, ``active_only``).
    """
    if filters.search and len(filters.search.strip()) < 1:
        raise HTTPException(status_code=400, detail="Invalid search parameter")

    # Build DB query respecting filters.
    q = filters
    rows = await member_crud.search_multi(db, q, skip=0, limit=10000)
    members = rows

    if not members:
        # Empty result — return a valid CSV with just the header.
        header = (
            "id,nom,prenom,email,annee,specialite,date_adhesion,is_active,skills,score\n"
        )
        return StreamingResponse(
            io.StringIO(header),
            media_type="text/csv",
            headers={
                "Content-Disposition": "attachment; filename=memberinsight_export.csv",
            },
        )

    # Build MemberExportRow rows with latest score and skills list.
    export_rows: list[MemberExportRow] = []
    for m in members:
        # latest score (or None)
        latest_score: float | None = None
        score_rows = await member_crud.get_member_scores(db, m.id)
        if score_rows:
            latest_score = max(s.score for s in score_rows)

        skills_list: list[str] = []
        skills_rows = await member_crud.get_member_skills(db, m.id)
        for ms in skills_rows:
            skill = await db.execute(select(Skill).filter(Skill.id == ms.skill_id))
            sk = skill.scalar_one()
            skills_list.append(sk.nom)

        export_rows.append(
            MemberExportRow(
                id=m.id,
                nom=m.nom,
                prenom=m.prenom,
                email=m.email,
                annee=m.annee,
                specialite=m.specialite,
                date_adhesion=m.date_adhesion,
                is_active=m.is_active,
                skills=",".join(sorted(skills_list)),
                score=latest_score,
            )
        )

    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=",", quoting=csv.QUOTE_MINIMAL)
    writer.writerow(
        [
            "id",
            "nom",
            "prenom",
            "email",
            "annee",
            "specialite",
            "date_adhesion",
            "is_active",
            "skills",
            "score",
        ]
    )
    for row in export_rows:
        writer.writerow(row.to_csv_row())

    contents = buf.getvalue()
    disposition = f"attachment; filename=memberinsight_export.csv"
    return StreamingResponse(
        io.StringIO(contents),
        media_type="text/csv",
        headers={
            "Content-Type": "text/csv",
            "Content-Disposition": disposition,
        },
    )
