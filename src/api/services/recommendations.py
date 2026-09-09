"""Rule-based member recommendations (cahier des charges, Phase D).

Pure business rules, no DB access: the route gathers the facts and calls
``build_recommendations``. Rules (in output order):

1. No *validated* certification -> suggest an IEEE certification aligned
   with the member's specialty.
2. Few participations -> point at upcoming events.
3. Current score below the at-risk threshold -> reactivation plan.

A fully engaged member (validated cert, enough participations, healthy
score) gets an empty list.
"""
from src.api.schemas.profile import Recommendation

# "Few participations": fewer than this many events attended in total.
FEW_PARTICIPATIONS_THRESHOLD = 3

# At-risk threshold, consistent with the 0-10 barème dashboard (ADR-0001).
AT_RISK_THRESHOLD = 4.0

# How many upcoming events to name in the "events" recommendation.
UPCOMING_EVENTS_LIMIT = 3

# Specialty (lowercased) -> suggested IEEE certification.
CERT_SUGGESTIONS = {
    "data science": "IEEE Data Analytics certification",
    "software engineering": "IEEE Software Engineering certification (SWEBOK)",
    "computer science": "IEEE Computer Society certification",
    "embedded systems": "IEEE Embedded Systems certification",
    "electrical engineering": "IEEE Power & Energy certification",
    "biomedical engineering": "IEEE Engineering in Medicine & Biology certification",
    "mechanical engineering": "IEEE Robotics & Automation certification",
}


def _cert_suggestion(specialite: str) -> str:
    return CERT_SUGGESTIONS.get(specialite.strip().lower())


def build_recommendations(
    *,
    specialite: str,
    has_validated_certification: bool,
    participation_count: int,
    current_score: float | None,
    upcoming_event_titles: list[str],
) -> list[Recommendation]:
    """Compute the ordered recommendation list for one member."""
    recs: list[Recommendation] = []

    if not has_validated_certification:
        suggested = _cert_suggestion(specialite)
        if suggested:
            message = (
                f"No validated certification yet — consider the {suggested} "
                f"to strengthen a {specialite} profile."
            )
        else:
            message = (
                f"No validated certification yet — consider an IEEE "
                f"certification aligned with {specialite}."
            )
        recs.append(Recommendation(type="certification", message=message))

    if participation_count < FEW_PARTICIPATIONS_THRESHOLD:
        names = upcoming_event_titles[:UPCOMING_EVENTS_LIMIT]
        if names:
            message = (
                f"Only {participation_count} event(s) attended so far — "
                f"upcoming events to join: {', '.join(names)}."
            )
        else:
            message = (
                f"Only {participation_count} event(s) attended so far — "
                f"check the events calendar for upcoming activities."
            )
        recs.append(Recommendation(type="events", message=message))

    if current_score is not None and current_score < AT_RISK_THRESHOLD:
        message = (
            f"Engagement score {current_score}/10 is below the at-risk "
            f"threshold ({AT_RISK_THRESHOLD}) — plan a reactivation: attend "
            f"an event, take a committee role, or earn a certification."
        )
        recs.append(Recommendation(type="reactivation", message=message))

    return recs
