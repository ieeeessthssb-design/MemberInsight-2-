"""
White-box tests for configuration and database internals.

Tests settings loading, env var behavior, engine creation,
session factory, and dependency injection override mechanism.
"""
import os

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.config import Settings, get_settings
from src.api.database import Base, engine, async_session_factory
from src.api.dependencies import get_db


# ══════════════════════════════════════════════════════════════
# Config Internals
# ══════════════════════════════════════════════════════════════

class TestConfigInternals:
    def test_get_settings_returns_singleton(self):
        """get_settings() should return the same instance on repeated calls."""
        s1 = get_settings()
        s2 = get_settings()
        assert s1 is s2

    def test_settings_has_required_fields(self):
        s = get_settings()
        assert hasattr(s, 'DATABASE_URL')
        assert hasattr(s, 'APP_NAME')
        assert hasattr(s, 'APP_VERSION')
        assert hasattr(s, 'DEBUG')
        assert hasattr(s, 'CORS_ORIGINS')
        assert hasattr(s, 'DATABASE_ECHO')

    def test_settings_defaults(self):
        s = Settings()
        assert s.APP_NAME == "MemberInsight API"
        assert s.APP_VERSION == "0.1.0"
        assert s.DEBUG is False
        assert s.DATABASE_ECHO is False

    def test_settings_database_url_override(self):
        """Settings should accept DATABASE_URL from env."""
        s = Settings(DATABASE_URL="postgresql+asyncpg://test:test@localhost/test")
        assert s.DATABASE_URL == "postgresql+asyncpg://test:test@localhost/test"

    def test_settings_cors_origins_is_list(self):
        s = get_settings()
        assert isinstance(s.CORS_ORIGINS, list)

    def test_settings_model_config_loads_env_file(self):
        """Settings should have env_file configured."""
        assert Settings.model_config.get('env_file') == '.env'


# ══════════════════════════════════════════════════════════════
# Database Internals
# ══════════════════════════════════════════════════════════════

class TestDatabaseInternals:
    def test_base_class_is_declarative(self):
        """Base should be a DeclarativeBase subclass."""
        from sqlalchemy.orm import DeclarativeBase
        assert issubclass(Base, DeclarativeBase)

    def test_engine_is_async(self):
        """Engine should be an AsyncEngine."""
        from sqlalchemy.ext.asyncio import AsyncEngine
        assert isinstance(engine, AsyncEngine)

    def test_session_factory_type(self):
        """async_session_factory should produce AsyncSession instances."""
        assert async_session_factory.class_ is AsyncSession

    def test_base_has_metadata(self):
        """Base.metadata should contain all registered models."""
        table_names = list(Base.metadata.tables.keys())
        expected = {
            'members', 'skills', 'member_skill', 'certifications',
            'events', 'event_participation', 'travel_grant_applications',
            'engagement_scores'
        }
        assert expected.issubset(set(table_names))


# ══════════════════════════════════════════════════════════════
# Dependency Injection Internals
# ══════════════════════════════════════════════════════════════

class TestDependencyInjectionInternals:
    def test_get_db_is_async_generator(self):
        """get_db should be an async generator function."""
        import inspect
        assert inspect.isasyncgenfunction(get_db)

    @pytest.mark.asyncio
    async def test_get_db_yields_session(self):
        """get_db should yield an AsyncSession."""
        gen = get_db()
        session = await gen.__anext__()
        assert isinstance(session, AsyncSession)
        # Cleanup
        try:
            await gen.__anext__()
        except StopAsyncIteration:
            pass
