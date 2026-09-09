"""Tests for the human-readable IntegrityError messages.

The 409 handler used to return a generic "The request violates a database
constraint." for every case — the duplicate-email member update gave the
officer no clue what was wrong. These tests pin the translations:
- unit level: fake asyncpg exceptions (per SQLSTATE / constraint name)
- API level: real duplicate-email PUT returns the email-specific message
"""
import uuid
from datetime import date, timedelta

import pytest
from sqlalchemy.exc import IntegrityError

from src.api.exceptions import _constraint_message
from src.api.schemas.member import MemberCreate


def _pg_error(pgcode_arg: str, constraint: str | None = None) -> IntegrityError:
    """Build an IntegrityError that mimics asyncpg's rich orig exception."""

    class FakeAsyncPGError(Exception):
        pgcode = pgcode_arg
        constraint_name = constraint
        table_name = "members"

    err = IntegrityError("stmt", {}, FakeAsyncPGError())
    return err


class TestConstraintMessageTranslation:
    def test_unique_email_names_the_email(self):
        msg = _constraint_message(_pg_error("23505", "members_email_key"))
        assert "email" in msg.lower()
        assert "already" in msg.lower()

    def test_unique_slug_message(self):
        msg = _constraint_message(_pg_error("23505", "members_slug_key"))
        assert "retry" in msg.lower()

    def test_unique_participation_composite(self):
        msg = _constraint_message(
            _pg_error("23505", "event_participation_member_id_event_id_key")
        )
        assert "already registered" in msg.lower()

    def test_unique_registration_email(self):
        msg = _constraint_message(
            _pg_error("23505", "registration_requests_email_key")
        )
        assert "already registered" in msg.lower()

    def test_unique_generic_fallback(self):
        msg = _constraint_message(_pg_error("23505", "skills_nom_key"))
        assert "already exists" in msg.lower()

    def test_fk_message(self):
        msg = _constraint_message(_pg_error("23503", "member_skill_member_id_fkey"))
        assert "linked" in msg.lower()

    def test_notnull_message(self):
        msg = _constraint_message(_pg_error("23502", None))
        assert "required field" in msg.lower()

    def test_check_message(self):
        msg = _constraint_message(_pg_error("23514", None))
        assert "allowed range" in msg.lower()

    def test_unknown_pgcode_falls_back_to_generic(self):
        msg = _constraint_message(_pg_error("99999", None))
        assert msg == "The request violates a database constraint."

    def test_missing_orig_falls_back_to_generic(self):
        err = IntegrityError("stmt", {}, Exception("plain"))
        msg = _constraint_message(err)
        assert msg == "The request violates a database constraint."


@pytest.mark.asyncio
class TestDuplicateEmailViaApi:
    async def test_put_duplicate_email_returns_actionable_message(
        self, auth_client, db_session
    ):
        from src.api.crud.member import member_crud

        # Two members; try to give the second the first one's email.
        m1 = await member_crud.create(db_session, obj_in=MemberCreate(
            nom="One", prenom="Ada", email="ada@example.net", annee="1A",
            specialite="AI", date_adhesion=date.today(),
        ))
        m2 = await member_crud.create(db_session, obj_in=MemberCreate(
            nom="Two", prenom="Bob", email="bob@example.net", annee="2A",
            specialite="AI", date_adhesion=date.today(),
        ))

        res = await auth_client.put(f"/api/v1/members/{m2.id}",
                                    json={"email": "ada@example.net"})
        assert res.status_code == 409
        detail = res.json()["detail"]
        assert "email" in detail.lower()
        assert "already" in detail.lower()
        # Sanity: the generic wording must be gone for this case.
        assert detail != "The request violates a database constraint."
