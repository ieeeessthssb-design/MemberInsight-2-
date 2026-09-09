"""
Seed the database with fake data from CSV files.

Usage: python -m src.api.seed            # seeds only if the DB is empty
       python -m src.api.seed --reset    # wipes all data and reseeds from scratch
"""
import asyncio
import sys
import uuid
from datetime import timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import func, select, text

from src.api.config import get_settings
from src.api.database import engine, async_session_factory
from src.api.models import (
    Member, Skill, MemberSkill, Certification,
    Event, EventParticipation, TravelGrantApplication, EngagementScore,
    Officer, RegistrationRequest, Specialty,
)
from src.api.security import hash_password
from src.api.services.slugs import derive_member_slug, derive_event_slug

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


async def seed(reset: bool = False):
    print(f"Reading CSV files from: {DATA_DIR}")

    # ── Idempotency guard ─────────────────────────────────
    async with async_session_factory() as session:
        existing = (
            await session.execute(select(func.count()).select_from(Member))
        ).scalar_one()
        if existing > 0:
            if not reset:
                print(f"[SKIP] Database already contains {existing} members.")
                print("       Run 'python -m src.api.seed --reset' to wipe and reseed.")
                return
            print(f"[RESET] Wiping existing data ({existing} members)...")
            await session.execute(text(
                "TRUNCATE TABLE engagement_vectors, engagement_scores, travel_grant_applications, "
                "event_participation, certifications, member_skill, skills, "
                "events, members, officers RESTART IDENTITY CASCADE"
            ))
            await session.commit()
            print("  [OK] All tables cleared")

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
                slug=derive_member_slug(
                    uuid.UUID(str(row["id"])), row["prenom"], row["nom"]
                ),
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
                slug=derive_event_slug(row["titre"], suffix=str(row["id"])),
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

    # ── Engagement Vectors (v2 analytics cache) ──────────
    from src.api.models.engagement_vector import EngagementVector

    vectors_path = DATA_DIR / "engagement_vectors.csv"
    if vectors_path.exists():
        vectors_df = pd.read_csv(vectors_path)
        print(f"  Engagement Vectors: {len(vectors_df)} rows")
        async with async_session_factory() as session:
            for _, row in vectors_df.iterrows():
                # The column is timestamptz: localize the naive CSV timestamp.
                dc = parse_datetime(row["date_calcul"])
                if dc.tzinfo is None:
                    dc = dc.replace(tzinfo=timezone.utc)
                session.add(EngagementVector(
                    member_id=parse_uuid(row["member_id"]),
                    date_calcul=dc,
                    v_activity=float(row["v_activity"]),
                    v_contribution=float(row["v_contribution"]),
                    v_learning=float(row["v_learning"]),
                    v_consistency=float(row["v_consistency"]),
                    v_tenure=float(row["v_tenure"]),
                    penalty=float(row["penalty"]),
                    composite=float(row["composite"]),
                    segment=str(row["segment"]),
                    risk_pct=float(row["risk_pct"]),
                ))
            await session.commit()
        print("  [OK] Engagement Vectors seeded")
    else:
        print("  [--] engagement_vectors.csv not found — run scoring_v2 first")

    # ── Fix identity sequences ────────────────────────────
    # The seed inserts explicit integer IDs, which does not advance the
    # underlying PostgreSQL sequences. Bump them so future INSERTs from
    # the API (e.g. "Add Event" in the UI) don't collide with seeded PKs.
    async with async_session_factory() as session:
        for table in ("events", "skills", "certifications", "travel_grant_applications"):
            await session.execute(text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table}), 1))"
            ))
        await session.commit()
    print("  [OK] Identity sequences aligned with seeded IDs")

    # Initial super-admin officer (JWT auth) — the only account that can
    # review registrations, read the audit trail and edit predefined data.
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
                role="super_admin",
            )
            session.add(officer)
            await session.commit()
            print(f"  [OK] Super admin officer seeded ({settings.OFFICER_EMAIL})")
        else:
            if existing.role != "super_admin":
                existing.role = "super_admin"
                await session.commit()
                print(f"  [OK] Officer {settings.OFFICER_EMAIL} upgraded to super_admin")
            else:
                print(f"  [--] Super admin already exists ({settings.OFFICER_EMAIL})")

    # Predefined specialties (super-admin editable in the UI).
    async with async_session_factory() as session:
        existing = (
            await session.execute(select(Specialty))
        ).scalars().all()
        if not existing:
            for nom in ("AI", "CyberSecurity", "DataScience", "Networks",
                        "SoftwareEngineering", "EmbeddedSystems"):
                session.add(Specialty(nom=nom))
            await session.commit()
            print(f"  [OK] {6} specialties seeded")
        else:
            print(f"  [--] Specialties already exist ({len(existing)})")

    # One demo pending registration so the admin review page is not empty.
    async with async_session_factory() as session:
        existing = (
            await session.execute(
                select(RegistrationRequest).where(
                    RegistrationRequest.email == "demo.applicant@ieee.org"
                )
            )
        ).scalar_one_or_none()
        if existing is None:
            session.add(
                RegistrationRequest(
                    email="demo.applicant@ieee.org",
                    nom="Applicant",
                    prenom="Demo",
                    password_hash=hash_password("demo-password-123"),
                    status="pending",
                )
            )
            await session.commit()
            print("  [OK] Demo pending registration seeded (demo.applicant@ieee.org)")
        else:
            print("  [--] Demo registration already exists")

    print("\n[DONE] Database seeded successfully!")


if __name__ == "__main__":
    asyncio.run(seed(reset="--reset" in sys.argv))
