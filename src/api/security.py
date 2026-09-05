"""Password hashing and JWT helpers for officer authentication.

- Passwords are hashed with PBKDF2-HMAC-SHA256 (stdlib ``hashlib``), salted
  per user. Storage format: ``pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>``.
- Access tokens are signed JWTs (HS256) carrying the officer id in ``sub``.
"""
from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets

import jwt

from src.api.config import get_settings

PBKDF2_ITERATIONS = 200_000
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    """Hash a plaintext password with PBKDF2-HMAC-SHA256."""
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS
    )
    return (
        f"pbkdf2_sha256${PBKDF2_ITERATIONS}"
        f"${salt.hex()}${digest.hex()}"
    )


def verify_password(password: str, hashed: str) -> bool:
    """Verify a plaintext password against a stored ``hash_password`` value."""
    try:
        scheme, iterations, salt_hex, digest_hex = hashed.split("$")
        if scheme != "pbkdf2_sha256":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), salt, int(iterations)
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, AttributeError):
        return False


def create_access_token(officer_id: str, expires_minutes: int | None = None) -> str:
    """Create a signed JWT for the given officer id."""
    settings = get_settings()
    minutes = expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(officer_id),
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> str | None:
    """Decode a JWT and return the officer id (``sub``), or None if invalid."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[ALGORITHM])
        return payload.get("sub")
    except jwt.PyJWTError:
        return None