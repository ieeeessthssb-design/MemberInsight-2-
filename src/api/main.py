from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.config import get_settings
from src.api.routes import members, skills, certifications, events, participations, travel_grants, engagement

settings = get_settings()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Health check
    @app.get("/api/v1/health", tags=["Health"])
    async def health_check():
        return {"status": "ok", "version": settings.APP_VERSION}

    # Register routers
    app.include_router(members.router, prefix="/api/v1/members", tags=["Members"])
    app.include_router(skills.router, prefix="/api/v1/skills", tags=["Skills"])
    app.include_router(certifications.router, prefix="/api/v1/certifications", tags=["Certifications"])
    app.include_router(events.router, prefix="/api/v1/events", tags=["Events"])
    app.include_router(participations.router, prefix="/api/v1/participations", tags=["Participations"])
    app.include_router(travel_grants.router, prefix="/api/v1/travel-grants", tags=["Travel Grants"])
    app.include_router(engagement.router, prefix="/api/v1/engagement-scores", tags=["Engagement Scores"])

    return app


app = create_app()
