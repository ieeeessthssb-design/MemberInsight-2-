"""Global exception handlers for consistent error responses."""
import logging
import re
import traceback

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

logger = logging.getLogger("memberinsight")

# Postgres SQLSTATE codes we translate into user-facing messages.
_PG_UNIQUE, _PG_FK, _PG_NOTNULL, _PG_CHECK = "23505", "23503", "23502", "23514"

_CONSTRAINT_IN_TEXT = re.compile(r'constraint "([^"]+)"')


def _extract_constraint_name(orig: Exception) -> str:
    """Best-effort constraint name from the asyncpg error.

    SQLAlchemy's asyncpg adapter does not always surface the
    ``constraint_name`` attribute on the wrapped exception, but the
    message text always contains ``constraint "<name>"``.
    """
    name = getattr(orig, "constraint_name", "") or ""
    if name:
        return name
    match = _CONSTRAINT_IN_TEXT.search(str(orig))
    return match.group(1) if match else ""


def _constraint_message(exc: IntegrityError) -> str:
    """Translate a raw IntegrityError into an actionable user-facing message.

    asyncpg exposes ``constraint_name`` / ``pgcode`` on the original
    exception (``exc.orig``); when unavailable we fall back to the
    generic sentence.
    """
    orig = getattr(exc, "orig", None)
    if orig is None:
        return "The request violates a database constraint."

    pgcode = getattr(orig, "pgcode", "") or ""
    constraint = _extract_constraint_name(orig).lower()

    if pgcode == _PG_UNIQUE:
        # Account/registration contexts first (their email error differs
        # from the member one), then member-specific, then generic.
        if "registration_requests" in constraint or "officers" in constraint:
            return "This email address is already registered."
        if "email" in constraint:
            return "This email address is already used by another member."
        if "slug" in constraint:
            return "This record's URL identifier collides with an existing one. Please retry."
        if "event_participation" in constraint or (
            "member" in constraint and "event" in constraint
        ):
            return "This member is already registered for this event."
        return "A record with these details already exists."

    if pgcode == _PG_FK:
        return (
            "This record is linked to other data (events, scores, ...) and "
            "cannot be removed or attached that way."
        )
    if pgcode == _PG_NOTNULL:
        return "A required field is missing."
    if pgcode == _PG_CHECK:
        return "One of the values is outside the allowed range."

    return "The request violates a database constraint."


def register_exception_handlers(app: FastAPI) -> None:
    """Register all global exception handlers on the app."""

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError):
        """Handle database integrity constraint violations (409)."""
        message = _constraint_message(exc)
        logger.warning("Integrity error: %s -> %s", exc.orig, message)
        return JSONResponse(
            status_code=409,
            content={
                "error": "Database Constraint Violation",
                "detail": message,
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def sqlalchemy_error_handler(request: Request, exc: SQLAlchemyError):
        """Handle unexpected database errors (500)."""
        logger.error("Database error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={
                "error": "Database Error",
                "detail": "An unexpected database error occurred.",
            },
        )

    @app.exception_handler(Exception)
    async def generic_error_handler(request: Request, exc: Exception):
        """Handle all unhandled exceptions (500)."""
        logger.error("Unhandled error: %s\n%s", exc, traceback.format_exc())
        return JSONResponse(
            status_code=500,
            content={
                "error": "Internal Server Error",
                "detail": "An unexpected error occurred.",
            },
        )
