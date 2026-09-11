"""Production database bootstrap.

Creates the full schema from the current ORM models (the same truth the
test-suite uses) and guarantees the initial super-admin officer exists.

Idempotent: safe to run on every deploy. Existing tables/data are left
untouched; missing tables are created; the super-admin is created only
if its email is absent.

Usage (from the repo root):
    python -m src.api.init_db
"""

import asyncio
import re

from sqlalchemy import func, select, text

from src.api.config import get_settings
from src.api.database import Base, async_session_factory, engine
import src.api.models  # noqa: F401 — populates Base.metadata
from src.api.models import Event, Officer
from src.api.security import hash_password
from src.api.services.images import shrink_data_uri
from src.api.services.vector_cache import populate_vector_cache_if_empty

# Placeholders used in docs/DEPLOYMENT.md examples and render.yaml comments.
_PLACEHOLDER_PATTERNS = (
    r"//user:PASSWORD@",
    r"//USER:PASSWORD@",
    r"//user:pass@",
    r"//user:\*\*\*@",
    r"@ep-x{3,}",  # ep-xxx / ep-xxxx placeholder hosts
)


def guard_placeholder_url(url: str) -> None:
    """Fail fast when DATABASE_URL still contains documentation placeholders.

    Without this, asyncpg reports a bare ``InvalidPasswordError`` for the
    placeholder username and the root cause (template pasted literally) is
    not obvious from the deploy log.
    """
    for pattern in _PLACEHOLDER_PATTERNS:
        if re.search(pattern, url):
            raise RuntimeError(
                "DATABASE_URL still contains a documentation placeholder "
                f"(matched /{pattern}/). Copy the real connection string from "
                "the Neon Dashboard (Project → Connection Details), keep the "
                "postgresql+asyncpg:// prefix and ?sslmode=require, then set "
                "it in Render → Environment → DATABASE_URL and redeploy."
            )


async def init_db() -> None:
    guard_placeholder_url(get_settings().DATABASE_URL)

    # 1. Schema — create missing tables from the ORM models.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Light-weight idempotent column migrations (create_all only adds
        # missing *tables*, never widens existing *columns*).
        # members.annee was VARCHAR(5); 'Graduate' (8 chars) needs more.
        await conn.execute(text(
            "ALTER TABLE members ALTER COLUMN annee TYPE VARCHAR(20)"
        ))

    # 2. Keep identity sequences aligned if data was inserted with
    #    explicit integer PKs (e.g. by the CSV seeder).
    async with async_session_factory() as session:
        for table in ("events", "skills", "certifications", "travel_grant_applications"):
            await session.execute(text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table}), 1))"
            ))
        await session.commit()

    # 2b. One-time cleanup: shrink banners stored before server-side
    #     downscaling existed (a single 1.9 MB data URI made every /events
    #     response huge). Idempotent — shrunk rows no longer exceed the
    #     threshold and are skipped on subsequent runs.
    async with async_session_factory() as session:
        result = await session.execute(
            select(Event).where(func.length(Event.banner) > 150_000)
        )
        big = list(result.scalars().all())
        if big:
            for ev in big:
                ev.banner = shrink_data_uri(ev.banner)
            await session.commit()
            print(f"[init_db] shrunk {len(big)} oversized banner(s)")

    # 3. Guarantee the initial super-admin officer exists.
    settings = get_settings()
    async with async_session_factory() as session:
        existing = (
            await session.execute(
                select(Officer).where(Officer.email == settings.OFFICER_EMAIL)
            )
        ).scalar_one_or_none()
        if existing is None:
            session.add(Officer(
                email=settings.OFFICER_EMAIL,
                password_hash=hash_password(settings.OFFICER_PASSWORD),
                nom="Admin",
                role="super_admin",
            ))
            await session.commit()
            print(f"[init_db] super admin created: {settings.OFFICER_EMAIL}")
        else:
            print(f"[init_db] super admin already exists: {settings.OFFICER_EMAIL}")

    # 4. Populate the v2 engagement-vector cache when empty. Member
    #    profiles read their radar / segment / attrition widgets from this
    #    table; without this step a fresh deployment shows them for no
    #    member until an admin triggers a manual recompute.
    async with async_session_factory() as session:
        populated = await populate_vector_cache_if_empty(session)
        if populated:
            await session.commit()
            print("[init_db] engagement vector cache populated")
        else:
            print("[init_db] engagement vector cache already populated")


if __name__ == "__main__":
    asyncio.run(init_db())
