"""Tests for JWT officer authentication and RBAC (ADR-0003).

Covers login, admin-only registration, token validation edge cases,
password hashing, and the RBAC matrix on every member-data router.
"""
import uuid

import pytest
from sqlalchemy import text

from src.api.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from tests.conftest import TEST_OFFICER_PASSWORD

LOGIN = "/api/v1/auth/login"
REGISTER = "/api/v1/auth/register"
ME = "/api/v1/auth/me"


def _auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _register_payload(**overrides) -> dict:
    payload = {
        "email": f"user.{uuid.uuid4().hex[:8]}@test.com",
        "password": "password-123",
        "nom": "New Officer",
    }
    payload.update(overrides)
    return payload


class TestPasswordHashing:
    def test_roundtrip(self):
        hashed = hash_password("secret123")
        assert hashed != "secret123"
        assert verify_password("secret123", hashed)
        assert not verify_password("wrong", hashed)

    def test_salts_are_unique_per_hash(self):
        assert hash_password("same") != hash_password("same")

    def test_verify_rejects_malformed_storage(self):
        assert not verify_password("x", "not-a-valid-hash")
        assert not verify_password("x", "")
        assert not verify_password("x", "bcrypt$10$whatever")

    def test_verify_rejects_wrong_scheme(self):
        # Valid PBKDF2 format but a different scheme prefix.
        assert not verify_password("x", "argon2$3$salt$deadbeef")

    def test_verify_rejects_non_hex_salt(self):
        assert not verify_password("x", "pbkdf2_sha256$100$zz$deadbeef")

    def test_verify_rejects_non_numeric_iterations(self):
        assert not verify_password("x", "pbkdf2_sha256$abc$salt$deadbeef")

    def test_verify_rejects_none_and_bytes(self):
        assert not verify_password("x", None)
        assert not verify_password("x", 12345)

    def test_hash_format_is_self_describing(self):
        scheme, iterations, salt_hex, digest_hex = hash_password("p").split("$")
        assert scheme == "pbkdf2_sha256"
        assert int(iterations) > 0
        assert bytes.fromhex(salt_hex)
        assert bytes.fromhex(digest_hex)


class TestTokenClaims:
    def test_token_carries_sub_iat_exp(self):
        import jwt as pyjwt

        from src.api.config import get_settings

        token = create_access_token("officer-123")
        claims = pyjwt.decode(
            token,
            get_settings().SECRET_KEY,
            algorithms=["HS256"],
        )
        assert claims["sub"] == "officer-123"
        assert claims["iat"] <= claims["exp"]
        assert claims["exp"] - claims["iat"] == 60 * 60 * 24  # default expiry

    def test_custom_expiry_is_honoured(self):
        import jwt as pyjwt

        from src.api.config import get_settings

        token = create_access_token("officer-123", expires_minutes=5)
        claims = pyjwt.decode(
            token, get_settings().SECRET_KEY, algorithms=["HS256"]
        )
        assert claims["exp"] - claims["iat"] == 300


class TestDependencyGuards:
    """Unit tests for the FastAPI dependencies (401/403 branches)."""

    async def test_get_current_officer_missing_credentials(self, db_session):
        from fastapi import HTTPException

        from src.api.dependencies import get_current_officer

        with pytest.raises(HTTPException) as exc:
            await get_current_officer(credentials=None, db=db_session)
        assert exc.value.status_code == 401

    async def test_get_current_officer_non_uuid_subject(self, db_session):
        from fastapi import HTTPException

        from src.api.dependencies import get_current_officer

        class FakeCreds:
            credentials = create_access_token("not-a-uuid")

        with pytest.raises(HTTPException) as exc:
            await get_current_officer(credentials=FakeCreds(), db=db_session)
        assert exc.value.status_code == 401
        assert exc.value.detail == "Invalid token subject"

    async def test_get_current_officer_deleted_officer(self, db_session):
        """A valid token for an officer that no longer exists must 401."""
        from fastapi import HTTPException

        from src.api.dependencies import get_current_officer

        token = create_access_token(str(uuid.uuid4()))

        class FakeCreds:
            credentials = token

        with pytest.raises(HTTPException) as exc:
            await get_current_officer(credentials=FakeCreds(), db=db_session)
        assert exc.value.status_code == 401
        assert exc.value.detail == "Officer not found"

    async def test_get_current_officer_success(self, db_session, officer):
        from src.api.dependencies import get_current_officer

        class FakeCreds:
            credentials = create_access_token(str(officer.id))

        resolved = await get_current_officer(
            credentials=FakeCreds(), db=db_session
        )
        assert resolved.id == officer.id

    async def test_require_officer_passes_through(self, officer):
        from src.api.dependencies import require_officer

        assert await require_officer(current=officer) is officer

    async def test_require_admin_allows_admin(self, admin_officer):
        from src.api.dependencies import require_admin

        assert await require_admin(current=admin_officer) is admin_officer

    async def test_require_admin_rejects_officer(self, officer):
        from fastapi import HTTPException

        from src.api.dependencies import require_admin

        with pytest.raises(HTTPException) as exc:
            await require_admin(current=officer)
        assert exc.value.status_code == 403
        assert exc.value.detail == "Admin role required"


async def _boom_inside_session():
    """Helper used to trigger the rollback path of get_db."""
    raise RuntimeError("boom")


class TestGetDbSession:
    """get_db commit / rollback lifecycle (previously uncovered)."""

    async def test_get_db_commits_on_success(self):
        from src.api.database import async_session_factory
        from src.api.dependencies import get_db

        agen = get_db()
        session = await agen.__anext__()
        # Touch the DB so the session has real work to commit.
        result = await session.execute(text("SELECT 1"))
        assert result.scalar() == 1
        await agen.aclose()  # runs commit + close without error

    async def test_get_db_rolls_back_and_reraises_on_error(self):
        from src.api.database import async_session_factory
        from src.api.dependencies import get_db

        agen = get_db()
        session = await agen.__anext__()
        with pytest.raises(RuntimeError, match="boom"):
            try:
                await _boom_inside_session()
            except RuntimeError:
                # Simulate the request handler propagating the error:
                # the generator's except path must re-raise it.
                raise
        # Drive the exception through the generator itself.
        agen2 = get_db()
        await agen2.__anext__()
        with pytest.raises(RuntimeError, match="boom"):
            await agen2.athrow(RuntimeError("boom"))
        await agen.aclose()


class TestLogin:
    async def test_login_success_returns_token(self, client, officer):
        resp = await client.post(
            LOGIN,
            json={"email": officer.email, "password": TEST_OFFICER_PASSWORD},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["token_type"] == "bearer"
        assert data["access_token"]

    async def test_login_email_is_case_insensitive(self, client, officer):
        resp = await client.post(
            LOGIN,
            json={"email": officer.email.upper(), "password": TEST_OFFICER_PASSWORD},
        )
        assert resp.status_code == 200

    async def test_login_wrong_password(self, client, officer):
        resp = await client.post(
            LOGIN, json={"email": officer.email, "password": "wrong-password"}
        )
        assert resp.status_code == 401

    async def test_login_unknown_email(self, client):
        resp = await client.post(
            LOGIN, json={"email": "nobody@test.com", "password": "whatever"}
        )
        assert resp.status_code == 401
        assert resp.json()["detail"] == "Invalid email or password"

    async def test_login_is_public(self, client):
        """The endpoint is reachable without a token (401 comes from bad creds)."""
        resp = await client.post(
            LOGIN, json={"email": "a@b.com", "password": "x"}
        )
        assert resp.status_code == 401
        assert resp.json()["detail"] == "Invalid email or password"


class TestRegister:
    async def test_register_as_admin_then_login(self, client, admin_officer):
        token = create_access_token(str(admin_officer.id))
        payload = _register_payload()
        resp = await client.post(REGISTER, json=payload, headers=_auth(token))
        assert resp.status_code == 201
        body = resp.json()
        assert body["email"] == payload["email"]
        assert body["role"] == "officer"

        login = await client.post(
            LOGIN, json={"email": payload["email"], "password": payload["password"]}
        )
        assert login.status_code == 200

    async def test_register_as_admin_role(self, client, admin_officer):
        token = create_access_token(str(admin_officer.id))
        resp = await client.post(
            REGISTER, json=_register_payload(role="admin"), headers=_auth(token)
        )
        assert resp.status_code == 201
        assert resp.json()["role"] == "admin"

    async def test_register_forbidden_for_regular_officer(self, client, officer):
        token = create_access_token(str(officer.id))
        resp = await client.post(REGISTER, json=_register_payload(), headers=_auth(token))
        assert resp.status_code == 403

    async def test_register_requires_authentication(self, client):
        resp = await client.post(REGISTER, json=_register_payload())
        assert resp.status_code == 401

    async def test_register_duplicate_email_conflict(self, client, admin_officer):
        token = create_access_token(str(admin_officer.id))
        payload = _register_payload()
        assert (await client.post(REGISTER, json=payload, headers=_auth(token))).status_code == 201
        resp = await client.post(REGISTER, json=payload, headers=_auth(token))
        assert resp.status_code == 409

    async def test_register_invalid_email_format(self, client, admin_officer):
        token = create_access_token(str(admin_officer.id))
        resp = await client.post(
            REGISTER, json=_register_payload(email="not-an-email"), headers=_auth(token)
        )
        assert resp.status_code == 422

    async def test_register_short_password(self, client, admin_officer):
        token = create_access_token(str(admin_officer.id))
        resp = await client.post(
            REGISTER, json=_register_payload(password="short"), headers=_auth(token)
        )
        assert resp.status_code == 422

    async def test_register_unknown_role(self, client, admin_officer):
        token = create_access_token(str(admin_officer.id))
        resp = await client.post(
            REGISTER, json=_register_payload(role="superuser"), headers=_auth(token)
        )
        assert resp.status_code == 422


class TestMe:
    async def test_me_with_valid_token(self, client, officer):
        token = create_access_token(str(officer.id))
        resp = await client.get(ME, headers=_auth(token))
        assert resp.status_code == 200
        body = resp.json()
        assert body["email"] == officer.email
        assert body["nom"] == "Test Officer"
        assert body["role"] == "officer"

    async def test_me_without_token(self, client):
        assert (await client.get(ME)).status_code == 401

    async def test_me_with_garbage_token(self, client):
        resp = await client.get(ME, headers=_auth("not.a.jwt"))
        assert resp.status_code == 401

    async def test_me_with_expired_token(self, client, officer):
        token = create_access_token(str(officer.id), expires_minutes=-1)
        resp = await client.get(ME, headers=_auth(token))
        assert resp.status_code == 401

    async def test_me_with_token_of_missing_officer(self, client):
        token = create_access_token(str(uuid.uuid4()))
        resp = await client.get(ME, headers=_auth(token))
        assert resp.status_code == 401

    async def test_me_with_wrong_auth_scheme(self, client):
        resp = await client.get(ME, headers={"Authorization": "Basic abc123"})
        assert resp.status_code == 401


class TestRBACMatrix:
    PROTECTED_ROUTES = [
        "/api/v1/members/",
        "/api/v1/skills/",
        "/api/v1/certifications/",
        "/api/v1/events/",
        "/api/v1/participations/",
        "/api/v1/travel-grants/",
        "/api/v1/engagement-scores/",
        "/api/v1/stats/dashboard",
        "/api/v1/auth/me",
    ]

    @pytest.mark.parametrize("path", PROTECTED_ROUTES)
    async def test_route_requires_token(self, client, path):
        resp = await client.get(path)
        assert resp.status_code == 401, f"{path} should require a token"

    @pytest.mark.parametrize("path", PROTECTED_ROUTES)
    async def test_route_allows_officer(self, auth_client, path):
        resp = await auth_client.get(path)
        assert resp.status_code == 200, f"{path} should be accessible to an officer"

    async def test_health_is_public(self, client):
        resp = await client.get("/api/v1/health")
        assert resp.status_code == 200