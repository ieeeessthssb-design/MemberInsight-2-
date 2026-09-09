"""Regression tests for member creation with and without a photo.

Guards against the VARCHAR(500) truncation bug: a photo data URI is tens of
thousands of characters, so the column must be TEXT and must round-trip
byte-for-byte through create + re-fetch.
"""
import uuid

import pytest

from src.api.crud import member_crud
from src.api.schemas.member import MemberCreate


def _photo_data_uri(size: int) -> str:
    """A fake but realistically-sized data URI."""
    return "data:image/png;base64," + "A" * size


def _member_data(**overrides) -> MemberCreate:
    data = {
        "nom": "PhotoTest",
        "prenom": "User",
        "email": f"photo.{uuid.uuid4().hex[:8]}@test.com",
        "annee": "2A",
        "specialite": "AI",
        "date_adhesion": "2026-01-01",
    }
    data.update(overrides)
    return MemberCreate(**data)


@pytest.mark.asyncio
async def test_create_member_without_photo(db_session):
    """Baseline: creating a member without a photo works and leaves photo null."""
    member = await member_crud.create(db_session, obj_in=_member_data())
    assert member.id is not None
    assert member.photo is None
    assert member.slug  # slug still derived


@pytest.mark.asyncio
async def test_create_member_with_large_photo(db_session):
    """A 50 KB data URI must be stored byte-for-byte (regression for VARCHAR(500))."""
    photo = _photo_data_uri(50_000)
    member = await member_crud.create(db_session, obj_in=_member_data(photo=photo))
    assert member.photo == photo
    assert len(member.photo) == len(photo)


@pytest.mark.asyncio
async def test_photo_round_trips_through_get(db_session):
    """After re-fetching from the DB the photo must be identical (no truncation)."""
    photo = _photo_data_uri(80_000)
    member = await member_crud.create(db_session, obj_in=_member_data(photo=photo))
    fetched = await member_crud.get(db_session, member.id)
    assert fetched is not None
    assert fetched.photo == photo


@pytest.mark.asyncio
async def test_photo_column_is_text(db_session):
    """The column type itself must be unbounded TEXT, not VARCHAR(500)."""
    from src.api.models.member import Member

    col_type = Member.__table__.c.photo.type
    assert col_type.python_type is str
    assert getattr(col_type, "length", None) is None, (
        "photo must be unbounded TEXT, got VARCHAR with length "
        f"{col_type.length} — data URIs will be truncated/rejected"
    )
