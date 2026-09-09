"""Response models for the member profile aggregate and recommendations.

Phase D of the plan: the profile endpoint composes everything known about
a member (identity, skills, certifications, event participations, score
history) and the recommendations endpoint returns simple rule-based
suggestions for officers.
"""
import uuid
from datetime import date, datetime

from pydantic import BaseModel


class ProfileCertification(BaseModel):
    """One certification owned by the member."""

    id: int
    nom: str
    date_obtention: date
    validee: bool


class ProfileParticipation(BaseModel):
    """One event the member took part in (most recent first)."""

    event_id: int
    event_title: str
    event_type: str
    role: str
    date: datetime


class ScorePoint(BaseModel):
    """One entry of the engagement-score history (oldest first)."""

    score: float
    date_calcul: datetime
    details: dict | None = None


class MemberProfile(BaseModel):
    """Full profile aggregate for the member detail view."""

    id: uuid.UUID
    prenom: str
    nom: str
    email: str
    annee: str
    specialite: str
    date_adhesion: date
    is_active: bool
    photo: str | None = None
    skills: list[str]
    certifications: list[ProfileCertification]
    participations: list[ProfileParticipation]
    current_score: float | None
    score_history: list[ScorePoint]  # oldest -> newest


class Recommendation(BaseModel):
    """A single rule-based suggestion shown to officers."""

    type: str  # certification | events | reactivation
    message: str
