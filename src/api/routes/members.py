import uuid
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
import csv
import io

from fastapi.responses import StreamingResponse

from src.api.crud import member_crud, skill_crud
from src.api.models import (
    Certification,
    EngagementScore,
    Event,
    EventParticipation,
    Member,
    MemberSkill,
    Skill,
)
from src.api.schemas.member import (
    ExtendedMemberQuery,
    MemberCreate,
    MemberExportRow,
    MemberUpdate,
    MemberResponse,
)
from src.api.schemas.profile import (
    MemberProfile,
    ProfileCertification,
    ProfileParticipation,
    Recommendation,
    ScorePoint,
)
from src.api.schemas.skill import SkillResponse
from src.api.schemas.certification import CertificationResponse
from src.api.schemas.engagement import EngagementResponse
from src.api.services.recommendations import (
    UPCOMING_EVENTS_LIMIT,
    build_recommendations,
)
from src.api.services.scores import refresh_member_score

router = APIRouter()


async def _member_skill_rows(db: AsyncSession, member_id: uuid.UUID) -> list[Skill]:
    """Fresh query of a member's skills (avoids stale relationship state)."""
    result = await db.execute(
        select(Skill)
        .join(MemberSkill, MemberSkill.skill_id == Skill.id)
        .where(MemberSkill.member_id == member_id)
        .order_by(Skill.nom)
    )
    return list(result.scalars().all())


@router.get("/", response_model=list[MemberResponse])
async def list_members(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = False,
    annee: str | None = None,
    specialite: str | None = None,
    search: str | None = None,
    status: str | None = None,
    skills: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    """List all members with pagination and combinable filters (Phase E).

    ``annee``, ``specialite``, ``status`` and ``skills`` filter exact for
    the CSV-export path.  ``search`` is a loose name/email match (case-
    insensitive prefix).  Filters are combined with AND semantics.

    The ``active_only`` query param is deprecated in favour of
    ``?status=Active`` but remains supported for backward compatibility.
    """
    q = ExtendedMemberQuery(
        annee=annee,
        specialite=specialite,
        search=search,
        status=status,
        skills=skills,
        active_only=active_only,
    )
    members = await member_crud.search_multi(db, q, skip=skip, limit=limit)
    return members


@router.post("/", response_model=MemberResponse, status_code=201)
async def create_member(
    member_in: MemberCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new member."""
    existing = await member_crud.get_by_email(db, email=member_in.email)
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    member = await member_crud.create(db, obj_in=member_in)
    # Seed the score cache so a brand-new member has a 0.0 score row.
    await refresh_member_score(db, member.id)
    return member


@router.get("/by-slug/{slug}", response_model=MemberResponse)
async def get_member_by_slug(
    slug: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a member by URL slug (non-guessable deep links)."""
    member = await member_crud.get_by_slug(db, slug)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@router.get("/{member_id}", response_model=MemberResponse)
async def get_member(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get a member by ID with relationships."""
    member = await member_crud.get(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


@router.put("/{member_id}", response_model=MemberResponse)
async def update_member(
    member_id: uuid.UUID,
    member_in: MemberUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a member."""
    member = await member_crud.get(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    member = await member_crud.update(db, db_obj=member, obj_in=member_in)
    # Membership data (is_active, date_adhesion) feeds the barème.
    await refresh_member_score(db, member.id)
    return member


@router.delete("/{member_id}", status_code=204)
async def delete_member(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Delete a member."""
    member = await member_crud.remove(db, id=member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")


# ── Nested Resources ──

@router.get("/{member_id}/skills", response_model=list[SkillResponse])
async def get_member_skills(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all skills for a member."""
    member = await member_crud.get(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return [ms.skill for ms in member.skills]


@router.post("/{member_id}/skills/{skill_id}", response_model=list[SkillResponse], status_code=201)
async def assign_skill_to_member(
    member_id: uuid.UUID,
    skill_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Attach a skill to a member (idempotent)."""
    member = await member_crud.get(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    skill = await skill_crud.get(db, skill_id)
    if not skill:
        raise HTTPException(status_code=404, detail="Skill not found")
    existing = (
        await db.execute(
            select(MemberSkill).where(
                MemberSkill.member_id == member_id,
                MemberSkill.skill_id == skill_id,
            )
        )
    ).scalar_one_or_none()
    if existing is None:
        await skill_crud.add_member_skill(db, member_id=str(member_id), skill_id=skill_id)
    return await _member_skill_rows(db, member_id)


@router.delete("/{member_id}/skills/{skill_id}", response_model=list[SkillResponse])
async def remove_skill_from_member(
    member_id: uuid.UUID,
    skill_id: int,
    db: AsyncSession = Depends(get_db),
):
    """Detach a skill from a member."""
    member = await member_crud.get(db, member_id)
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    removed = await skill_crud.remove_member_skill(
        db, member_id=str(member_id), skill_id=skill_id
    )
    if not removed:
        raise HTTPException(status_code=404, detail="Skill not attached to this member")
    return await _member_skill_rows(db, member_id)


@router.get("/{member_id}/certifications", response_model=list[CertificationResponse])
async def get_member_certifications(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get all certifications for a member."""
    certs = await member_crud.get_member_certifications(db, member_id)
    return certs


@router.get("/{member_id}/scores", response_model=list[EngagementResponse])
async def get_member_scores(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Get engagement scores for a member."""
    scores = await member_crud.get_member_scores(db, member_id)
    return scores


# ── Profile aggregate & recommendations (Phase D) ───────────────────────────


@router.get("/{member_id}/profile", response_model=MemberProfile)
async def get_member_profile(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Aggregate identity, skills, certifications, participations and the
    engagement-score history for the member detail view."""
    member = (
        await db.execute(select(Member).where(Member.id == member_id))
    ).scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    skill_names = (
        await db.execute(
            select(Skill.nom)
            .join(MemberSkill, MemberSkill.skill_id == Skill.id)
            .where(MemberSkill.member_id == member_id)
            .order_by(Skill.nom)
        )
    ).scalars().all()
    cert_rows = (
        await db.execute(
            select(Certification)
            .where(Certification.member_id == member_id)
            .order_by(
                Certification.date_obtention.desc(), Certification.id.desc()
            )
        )
    ).scalars().all()
    part_rows = (
        await db.execute(
            select(EventParticipation, Event)
            .join(Event, EventParticipation.event_id == Event.id)
            .where(EventParticipation.member_id == member_id)
            .order_by(EventParticipation.date.desc())
        )
    ).all()
    score_rows = (
        await db.execute(
            select(EngagementScore)
            .where(EngagementScore.member_id == member_id)
            .order_by(EngagementScore.date_calcul.asc())
        )
    ).scalars().all()

    return MemberProfile(
        id=member.id,
        prenom=member.prenom,
        nom=member.nom,
        email=member.email,
        annee=member.annee,
        specialite=member.specialite,
        date_adhesion=member.date_adhesion,
        is_active=member.is_active,
        photo=member.photo,
        skills=list(skill_names),
        certifications=[
            ProfileCertification(
                id=c.id,
                nom=c.nom,
                date_obtention=c.date_obtention,
                validee=c.validee,
            )
            for c in cert_rows
        ],
        participations=[
            ProfileParticipation(
                event_id=part.event_id,
                event_title=event.titre,
                event_type=event.type,
                role=part.role,
                date=part.date,
            )
            for part, event in part_rows
        ],
        current_score=score_rows[-1].score if score_rows else None,
        score_history=[
            ScorePoint(
                score=s.score,
                date_calcul=s.date_calcul,
                details=s.details,
            )
            for s in score_rows
        ],
    )


@router.get("/{member_id}/recommendations", response_model=list[Recommendation])
async def get_member_recommendations(
    member_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """Rule-based suggestions for one member (Phase D): certification,
    upcoming events, or a reactivation plan for at-risk members."""
    member = (
        await db.execute(select(Member).where(Member.id == member_id))
    ).scalar_one_or_none()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    participation_count = (
        await db.execute(
            select(func.count())
            .select_from(EventParticipation)
            .where(EventParticipation.member_id == member_id)
        )
    ).scalar_one()

    validated_certs = (
        await db.execute(
            select(func.count())
            .select_from(Certification)
            .where(
                Certification.member_id == member_id,
                Certification.validee.is_(True),
            )
        )
    ).scalar_one()

    latest_score = (
        await db.execute(
            select(EngagementScore.score)
            .where(EngagementScore.member_id == member_id)
            .order_by(EngagementScore.date_calcul.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    upcoming_titles = (
        await db.execute(
            select(Event.titre)
            .where(Event.date >= date.today())
            .order_by(Event.date.asc())
            .limit(UPCOMING_EVENTS_LIMIT)
        )
    ).scalars().all()

    return build_recommendations(
        specialite=member.specialite,
        has_validated_certification=validated_certs > 0,
        participation_count=participation_count,
        current_score=latest_score,
        upcoming_event_titles=list(upcoming_titles),
    )
