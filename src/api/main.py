"""MemberInsight API — FastAPI application factory."""
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from fastapi import Depends

from src.api.config import get_settings
from src.api.dependencies import require_officer, require_super_admin
from src.api.exceptions import register_exception_handlers
from src.api.logging_config import configure_logging
from src.api.middleware import RequestIDMiddleware, TimingMiddleware
from src.api.routes import (
    auth,
    admin,
    reference,
    members,
    skills,
    exports,
    certifications,
    events,
    participations,
    travel_grants,
    engagement,
    vectors,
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
    # JSON list payloads compress well (the biggest one measured 1.9 MB raw);
    # gzip shrinks large JSON ~10x for a few ms of CPU.
    app.add_middleware(GZipMiddleware, minimum_size=1024)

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

    # Public access-application endpoints (register + status polling).
    app.include_router(
        admin.public_router, prefix="/api/v1/auth", tags=["Auth"]
    )

    # Super-admin: registrations review, audit trail, predefined data.
    app.include_router(
        admin.router,
        prefix="/api/v1/admin",
        tags=["Admin"],
        dependencies=[Depends(require_super_admin)],
    )

    # All member-data routers are behind officer authentication (RBAC).
    auth_deps = [Depends(require_officer)]
    app.include_router(
        members.router,
        prefix="/api/v1/members",
        tags=["Members"],
        dependencies=auth_deps,
    )

    # Officer-accessible reference data (specialties for member forms).
    app.include_router(
        reference.router,
        prefix="/api/v1/reference",
        tags=["Reference"],
        dependencies=auth_deps,
    )

    # Phase E: member search/filter + CSV export.
    app.include_router(
        exports.router,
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
        vectors.router,
        prefix="/api/v1/engagement-vectors",
        tags=["Engagement Vectors"],
        dependencies=auth_deps,
    )
    app.include_router(
        stats.router, prefix="/api/v1/stats", tags=["Dashboard"], dependencies=auth_deps
    )

    # --- Production SPA serving -------------------------------------------
    # When the built React app exists (deployed image), FastAPI serves it
    # and handles client-side routing fallback for hash-less deep links.
    # In development the dist/ folder is absent, so this is a no-op.
    dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
    if dist.is_dir() and (dist / "index.html").is_file():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")
        index_html = dist / "index.html"

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa_fallback(full_path: str):
            """Serve static files or index.html for client-side routes."""
            # Unknown API paths must stay JSON 404s, not the SPA shell.
            if full_path == "api" or full_path.startswith("api/"):
                return JSONResponse({"detail": "Not Found"}, status_code=404)
            candidate = (dist / full_path).resolve()
            if (
                full_path
                and candidate.is_file()
                and str(candidate).startswith(str(dist))
            ):
                return FileResponse(candidate)
            return FileResponse(index_html)

    return app


app = create_app()
