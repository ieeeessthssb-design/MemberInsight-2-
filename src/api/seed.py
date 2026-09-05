"""
Seed the database with fake data from CSV files.

Usage: python -m src.api.seed
"""
import asyncio
import uuid
from pathlib import Path

import pandas as pd
from sqlalchemy import select, text

from src.api.config import get_settings
from src.api.database import engine, async_session_factory
from src.api.models import (
    Member, Skill, MemberSkill, Certification,
    Event, EventParticipation, TravelGrantApplication, EngagementScore,
    Officer,
)
from src.api.security import hash_password

DATA_DIR = Path(__file__).parent.parent / "datascience_partie" / "fake_data"


def parse_uuid(val):
    """Convert string to UUID, handling any format issues."""
    try:
        return uuid.UUID(str(val))
    except (ValueError, AttributeError):
        return None


def parse_bool(val):
    """Convert string to boolean."""
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in ("true", "1", "yes")


def parse_datetime(val):
    """Convert string to datetime."""
    return pd.to_datetime(val)


async def seed():
    print(f"Reading CSV files from: {DATA_DIR}")

    # ── Members ──────────────────────────────────────────
    members_df = pd.read_csv(DATA_DIR / "members.csv")
    print(f"  Members: {len(members_df)} rows")

    async with async_session_factory() as session:
        for _, row in members_df.iterrows():
            member = Member(
                id=parse_uuid(row["id"]),
                nom=row["nom"],
                prenom=row["prenom"],
                email=row["email"],
                annee=row["annee"],
                specialite=row["specialite"],
                date_adhesion=pd.to_datetime(row["date_adhesion"]).date(),
                is_active=parse_bool(row["is_active"]),
            )
            session.add(member)
        await session.commit()
    print("  [OK] Members seeded")

    # ── Skills ───────────────────────────────────────────
    skills_df = pd.read_csv(DATA_DIR / "skills.csv")
    print(f"  Skills: {len(skills_df)} rows")

    async with async_session_factory() as session:
        for _, row in skills_df.iterrows():
            skill = Skill(id=int(row["id"]), nom=row["nom"])
            session.add(skill)
        await session.commit()
    print("  [OK] Skills seeded")

    # ── Member-Skill ─────────────────────────────────────
    ms_df = pd.read_csv(DATA_DIR / "member_skill.csv")
    print(f"  Member-Skill: {len(ms_df)} rows")

    async with async_session_factory() as session:
        for _, row in ms_df.iterrows():
            ms = MemberSkill(
                member_id=parse_uuid(row["member_id"]),
                skill_id=int(row["skill_id"]),
            )
            session.add(ms)
        await session.commit()
    print("  [OK] Member-Skill seeded")

    # ── Certifications ───────────────────────────────────
    certs_df = pd.read_csv(DATA_DIR / "certifications.csv")
    print(f"  Certifications: {len(certs_df)} rows")

    async with async_session_factory() as session:
        for _, row in certs_df.iterrows():
            cert = Certification(
                id=int(row["id"]),
                member_id=parse_uuid(row["member_id"]),
                nom=row["nom"],
                date_obtention=pd.to_datetime(row["date_obtention"]).date(),
                validee=parse_bool(row["validee"]),
            )
            session.add(cert)
        await session.commit()
    print("  [OK] Certifications seeded")

    # ── Events ───────────────────────────────────────────
    events_df = pd.read_csv(DATA_DIR / "events.csv")
    print(f"  Events: {len(events_df)} rows")

    async with async_session_factory() as session:
        for _, row in events_df.iterrows():
            event = Event(
                id=int(row["id"]),
                titre=row["titre"],
                date=pd.to_datetime(row["date"]).date(),
                type=row["type"],
            )
            session.add(event)
        await session.commit()
    print("  [OK] Events seeded")

    # ── Event Participation ──────────────────────────────
    parts_df = pd.read_csv(DATA_DIR / "event_participation.csv")
    print(f"  Participations: {len(parts_df)} rows")

    async with async_session_factory() as session:
        for _, row in parts_df.iterrows():
            part = EventParticipation(
                member_id=parse_uuid(row["member_id"]),
                event_id=int(row["event_id"]),
                role=row["role"],
                date=parse_datetime(row["date"]),
            )
            session.add(part)
        await session.commit()
    print("  [OK] Participations seeded")

    # ── Travel Grant Applications ────────────────────────
    grants_df = pd.read_csv(DATA_DIR / "travel_grant_applications.csv")
    print(f"  Travel Grants: {len(grants_df)} rows")

    async with async_session_factory() as session:
        for _, row in grants_df.iterrows():
            grant = TravelGrantApplication(
                id=int(row["id"]),
                member_id=parse_uuid(row["member_id"]),
                date_soumission=pd.to_datetime(row["date_soumission"]).date(),
                statut=row["statut"],
            )
            session.add(grant)
        await session.commit()
    print("  [OK] Travel Grants seeded")

    # ── Engagement Scores ────────────────────────────────
    scores_df = pd.read_csv(DATA_DIR / "engagement_scores.csv")
    print(f"  Engagement Scores: {len(scores_df)} rows")

    async with async_session_factory() as session:
        for _, row in scores_df.iterrows():
            import ast
            details = ast.literal_eval(row["details"]) if pd.notna(row["details"]) else None
            score = EngagementScore(
                member_id=parse_uuid(row["member_id"]),
                score=float(row["score"]),
                date_calcul=parse_datetime(row["date_calcul"]),
                details=details,
            )
            session.add(score)
        await session.commit()
    print("  [OK] Engagement Scores seeded")

    # Initial admin officer (JWT auth).
    settings = get_settings()
    async with async_session_factory() as session:
        existing = (
            await session.execute(
                select(Officer).where(Officer.email == settings.OFFICER_EMAIL)
            )
        ).scalar_one_or_none()
        if existing is None:
            officer = Officer(
                email=settings.OFFICER_EMAIL,
                password_hash=hash_password(settings.OFFICER_PASSWORD),
                nom="Admin",
                role="admin",
            )
            session.add(officer)
            await session.commit()
            print(f"  [OK] Admin officer seeded ({settings.OFFICER_EMAIL})")
        else:
            print(f"  [--] Admin officer already exists ({settings.OFFICER_EMAIL})")

    print("\n[DONE] Database seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed())
