"""Dashboard aggregation endpoints.

Data notes:
- ``engagement_scores`` may hold several rows per member (score history):
  the latest calculation per member (max ``date_calcul``) is used for
  score-based metrics (KPIs, distribution, leaderboard).
- Monthly activity and the participation heatmap are derived from
  ``event_participation.date`` rows.
- Engagement scores are on the official 0-10 scale (cahier des charges,
  barème implemented in ``src/datascience_partie/scoring.py``).
- "At risk" is defined as a member whose current engagement score is < 4.0.
"""
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.api.models import (
    Member,
    MemberSkill,
    Skill,
    EngagementScore,
    EventParticipation,
)
from src.api.schemas.stats import (
    DashboardKpis,
    DashboardStats,
    GroupCount,
    GrowthPoint,
    Heatmap,
    ScoreBand,
    TopMember,
    TopSkill,
    TrendPoint,
)

router = APIRouter()

AT_RISK_THRESHOLD = 4.0

# Score bands over the 0-10 engagement scale: [low, high).
SCORE_BANDS = [
    ("0-2", 0.0, 2.0),
    ("2-4", 2.0, 4.0),
    ("4-6", 4.0, 6.0),
    ("6-8", 6.0, 8.0),
    ("8-10", 8.0, float("inf")),
]

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

# Canonical academic years (cahier des charges: 1A-5A).
YEAR_ORDER = ["1A", "2A", "3A", "5A"]  # 1st, 2nd, 3rd, Graduate

TOP_SKILLS_LIMIT = 10


def _last_n_months(n: int, ref: date | None = None) -> list[str]:
    """Return the last ``n`` month keys ("YYYY-MM"), oldest first, ending at ``ref``."""
    y, m = (ref or date.today()).year, (ref or date.today()).month
    keys: list[str] = []
    for _ in range(n):
        keys.append(f"{y:04d}-{m:02d}")
        m -= 1
        if m == 0:
            m, y = 12, y - 1
    return list(reversed(keys))


def _last_n_week_starts(n: int, ref: date | None = None) -> list[date]:
    """Return the Monday dates of the last ``n`` ISO weeks, oldest first."""
    today = ref or date.today()
    current_monday = today - timedelta(days=today.weekday())
    return [current_monday - timedelta(weeks=i) for i in range(n - 1, -1, -1)]


def _band_for(score: float) -> str:
    for label, low, high in SCORE_BANDS:
        if low <= score < high:
            return label
    return SCORE_BANDS[-1][0]


@router.get("/dashboard", response_model=DashboardStats, tags=["Dashboard"])
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Aggregate counters and trends for the dashboard UI."""
    now = date.today()

    member_rows = (
        await db.execute(
            select(
                Member.id,
                Member.prenom,
                Member.nom,
                Member.annee,
                Member.specialite,
                Member.date_adhesion,
                Member.is_active,
            )
        )
    ).all()
    # Latest score per member: order ascending so the dict comprehension
    # below keeps the most recent calculation (score history is allowed).
    score_rows = (
        await db.execute(
            select(EngagementScore.member_id, EngagementScore.score)
            .order_by(EngagementScore.date_calcul.asc())
        )
    ).all()
    participation_rows = (
        await db.execute(select(EventParticipation.member_id, EventParticipation.date))
    ).all()
    skill_rows = (
        await db.execute(
            select(MemberSkill.member_id, Skill.nom)
            .join(Skill, MemberSkill.skill_id == Skill.id)
        )
    ).all()

    total_members = len(member_rows)
    active_members = sum(1 for m in member_rows if m.is_active)
    inactive_members = total_members - active_members

    score_by_member = {s.member_id: s.score for s in score_rows}
    scored_members = len(score_by_member)
    avg_engagement = (
        round(sum(score_by_member.values()) / scored_members, 1)
        if scored_members
        else None
    )
    at_risk_members = sum(1 for v in score_by_member.values() if v < AT_RISK_THRESHOLD)

    # ── Member growth: new members per month over the last 14 months ──
    growth_by_month = {}
    for m in member_rows:
        key = m.date_adhesion.strftime("%Y-%m")
        growth_by_month[key] = growth_by_month.get(key, 0) + 1
    member_growth = [
        GrowthPoint(month=key, count=growth_by_month.get(key, 0))
        for key in _last_n_months(14, now)
    ]

    # ── Monthly activity trend from participation dates (last 12 months) ──
    trend_months = set(_last_n_months(12, now))
    trend = {key: {"active": set(), "count": 0} for key in trend_months}
    for p in participation_rows:
        key = p.date.strftime("%Y-%m")
        if key in trend:
            trend[key]["active"].add(p.member_id)
            trend[key]["count"] += 1
    monthly_trend = [
        TrendPoint(
            month=key,
            active_members=len(trend[key]["active"]),
            participations=trend[key]["count"],
        )
        for key in sorted(trend)
    ]

    # ── Score distribution over the 0-10 scale bands ──
    band_counts = {label: 0 for label, _, _ in SCORE_BANDS}
    for score in score_by_member.values():
        band_counts[_band_for(score)] += 1
    score_distribution = [
        ScoreBand(label=label, count=band_counts[label]) for label, _, _ in SCORE_BANDS
    ]

    # ── Participation heatmap: last 12 weeks, 7 weekday rows ──
    week_starts = _last_n_week_starts(12, now)
    oldest = week_starts[0]
    counts = [[0] * len(week_starts) for _ in range(7)]
    for p in participation_rows:
        day = p.date.date()
        if day < oldest or day > now:
            continue
        idx = (day - oldest).days // 7
        if 0 <= idx < len(week_starts):
            counts[day.weekday()][idx] += 1
    heatmap = Heatmap(
        days=WEEKDAYS,
        week_starts=[d.isoformat() for d in week_starts],
        counts=counts,
    )

    # ── Member composition: by year (1A-5A) and specialty ──
    year_counts = {year: 0 for year in YEAR_ORDER}
    specialite_counts: dict[str, int] = {}
    for m in member_rows:
        year_counts[m.annee] = year_counts.get(m.annee, 0) + 1
        specialite_counts[m.specialite] = specialite_counts.get(m.specialite, 0) + 1
    members_by_year = [
        GroupCount(label=year, count=year_counts[year]) for year in YEAR_ORDER
    ]
    members_by_specialite = [
        GroupCount(label=label, count=count)
        for label, count in sorted(
            specialite_counts.items(),
            key=lambda pair: (-pair[1], pair[0].lower()),
        )
    ]

    # ── Top skills: most claimed skills across members (top 10) ──
    skill_counts: dict[str, int] = {}
    for row in skill_rows:
        skill_counts[row.nom] = skill_counts.get(row.nom, 0) + 1
    top_skills = [
        TopSkill(skill=nom, count=count)
        for nom, count in sorted(
            skill_counts.items(),
            key=lambda pair: (-pair[1], pair[0].lower()),
        )[:TOP_SKILLS_LIMIT]
    ]

    # ── Top members by current engagement score ──
    name_by_id = {m.id: m for m in member_rows}
    ranked = sorted(
        ((member_id, score) for member_id, score in score_by_member.items()),
        key=lambda pair: (-pair[1], name_by_id[pair[0]].prenom.lower()),
    )
    top_members = []
    for rank, (member_id, score) in enumerate(ranked[:10], start=1):
        member = name_by_id[member_id]
        top_members.append(
            TopMember(
                rank=rank,
                member_id=member_id,
                prenom=member.prenom,
                nom=member.nom,
                score=score,
            )
        )

    return DashboardStats(
        kpis=DashboardKpis(
            total_members=total_members,
            active_members=active_members,
            inactive_members=inactive_members,
            scored_members=scored_members,
            avg_engagement=avg_engagement,
            at_risk_members=at_risk_members,
        ),
        member_growth=member_growth,
        monthly_trend=monthly_trend,
        score_distribution=score_distribution,
        heatmap=heatmap,
        top_members=top_members,
        members_by_year=members_by_year,
        members_by_specialite=members_by_specialite,
        top_skills=top_skills,
    )
