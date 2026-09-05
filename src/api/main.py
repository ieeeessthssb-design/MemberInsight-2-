"""MemberInsight API — FastAPI application factory."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fastapi import Depends

from src.api.config import get_settings
from src.api.dependencies import require_officer
from src.api.exceptions import register_exception_handlers
from src.api.logging_config import configure_logging
from src.api.middleware import RequestIDMiddleware, TimingMiddleware
from src.api.routes import (
    auth,
    members,
    skills,
    certifications,
    events,
    participations,
    travel_grants,
    engagement,
    stats,
)

settings = get_settings()

# Configure logging on import
configure_logging(debug=settings.DEBUG)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_tags=[
            {"name": "Health", "description": "Health check endpoint"},
            {"name": "Members", "description": "CRUD operations for members"},
            {"name": "Skills", "description": "CRUD operations for skills"},
            {"name": "Certifications", "description": "CRUD operations for certifications"},
            {"name": "Events", "description": "CRUD operations for events"},
            {"name": "Participations", "description": "Member-event participation tracking"},
            {"name": "Travel Grants", "description": "Travel grant application management"},
            {"name": "Engagement Scores", "description": "Member engagement scoring"},
            {"name": "Dashboard", "description": "Aggregated stats for the dashboard"},
        ],
    )

    # --- Middleware (executed in reverse order: last added = first executed) ---

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Request timing
    app.add_middleware(TimingMiddleware)

    # Request ID tracing
    app.add_middleware(RequestIDMiddleware)

    # --- Exception handlers ---
    register_exception_handlers(app)

    # --- Health check ---
    @app.get("/api/v1/health", tags=["Health"])
    async def health_check():
        return {"status": "ok", "version": settings.APP_VERSION}

    # --- Register routers ---
    # Auth is public (login must be reachable without a token).
    app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])

    # All member-data routers are behind officer authentication (RBAC).
    auth_deps = [Depends(require_officer)]
    app.include_router(
        members.router,
        prefix="/api/v1/members",
        tags=["Members"],
        dependencies=auth_deps,
    )
    app.include_router(
        skills.router, prefix="/api/v1/skills", tags=["Skills"], dependencies=auth_deps
    )
    app.include_router(
        certifications.router,
        prefix="/api/v1/certifications",
        tags=["Certifications"],
        dependencies=auth_deps,
    )
    app.include_router(
        events.router, prefix="/api/v1/events", tags=["Events"], dependencies=auth_deps
    )
    app.include_router(
        participations.router,
        prefix="/api/v1/participations",
        tags=["Participations"],
        dependencies=auth_deps,
    )
    app.include_router(
        travel_grants.router,
        prefix="/api/v1/travel-grants",
        tags=["Travel Grants"],
        dependencies=auth_deps,
    )
    app.include_router(
        engagement.router,
        prefix="/api/v1/engagement-scores",
        tags=["Engagement Scores"],
        dependencies=auth_deps,
    )
    app.include_router(
        stats.router, prefix="/api/v1/stats", tags=["Dashboard"], dependencies=auth_deps
    )

    return app


app = create_app()
