"""Pydantic response models for dashboard aggregation stats."""
import uuid

from pydantic import BaseModel


class DashboardKpis(BaseModel):
    """Top-level counters for the dashboard KPI cards."""

    total_members: int
    active_members: int
    inactive_members: int
    scored_members: int
    avg_engagement: float | None
    at_risk_members: int


class TrendPoint(BaseModel):
    """One month of the monthly activity trend (from participation dates)."""

    month: str  # "YYYY-MM"
    active_members: int
    participations: int


class GrowthPoint(BaseModel):
    """New members joined in a given month (from date_adhesion)."""

    month: str  # "YYYY-MM"
    count: int


class ScoreBand(BaseModel):
    """Number of members whose latest engagement score falls in a band."""

    label: str
    count: int


class Heatmap(BaseModel):
    """Participation activity grid: 7 weekdays x N recent ISO weeks."""

    days: list[str]
    week_starts: list[str]  # ISO Monday dates, oldest first
    counts: list[list[int]]  # [day_index][week_index]


class GroupCount(BaseModel):
    """A label (year, specialty...) and the number of members in it."""

    label: str
    count: int


class TopSkill(BaseModel):
    """A skill and the number of members who claim it."""

    skill: str
    count: int


class TopMember(BaseModel):
    """A member ranked by current engagement score."""

    rank: int
    member_id: uuid.UUID
    prenom: str
    nom: str
    score: float


class DashboardStats(BaseModel):
    """Aggregated data powering the dashboard views."""

    kpis: DashboardKpis
    member_growth: list[GrowthPoint]  # last 14 months
    monthly_trend: list[TrendPoint]  # last 12 months
    score_distribution: list[ScoreBand]
    heatmap: Heatmap  # last 12 weeks
    top_members: list[TopMember]
    members_by_year: list[GroupCount]  # ordered 1A..5A
    members_by_specialite: list[GroupCount]  # count desc, then alphabetical
    top_skills: list[TopSkill]  # top 10, count desc, then alphabetical
