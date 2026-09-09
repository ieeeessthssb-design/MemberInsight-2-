"""Unit tests for normalize_database_url() in src/api/database.py.

Guards the Neon deployment path: asyncpg rejects libpq-only query params
(``sslmode``, ``channel_binding``) with ``TypeError: connect() got an
unexpected keyword argument 'sslmode'``, and plain ``postgresql://`` URLs
lack the asyncpg driver segment SQLAlchemy requires.
"""
import ssl

import pytest

from src.api.database import normalize_database_url


class TestDriverPromotion:
    def test_plain_postgresql_url_promoted_to_asyncpg(self):
        url, connect_args = normalize_database_url(
            "postgresql://user:pass@localhost:5432/memberinsight"
        )
        assert url == "postgresql+asyncpg://user:pass@localhost:5432/memberinsight"
        assert connect_args == {}

    def test_legacy_postgres_scheme_promoted(self):
        url, _ = normalize_database_url(
            "postgres://user:pass@localhost:5432/memberinsight"
        )
        assert url.startswith("postgresql+asyncpg://")

    def test_asyncpg_url_already_correct_unchanged(self):
        raw = "postgresql+asyncpg://user:pass@localhost:5432/memberinsight"
        url, connect_args = normalize_database_url(raw)
        assert url == raw
        assert connect_args == {}


class TestSslmodeHandling:
    def test_sslmode_require_moved_to_connect_args(self):
        url, connect_args = normalize_database_url(
            "postgresql+asyncpg://user:pass@ep-x.aws.neon.tech/memberinsight?sslmode=require"
        )
        assert "sslmode" not in url
        assert isinstance(connect_args.get("ssl"), ssl.SSLContext)

    def test_sslmode_disable_disables_tls(self):
        _, connect_args = normalize_database_url(
            "postgresql://u:p@h/db?sslmode=disable"
        )
        assert connect_args == {"ssl": False}

    def test_channel_binding_stripped(self):
        url, connect_args = normalize_database_url(
            "postgresql://u:p@ep-x.aws.neon.tech/db?sslmode=require&channel_binding=require"
        )
        assert "channel_binding" not in url
        assert "sslmode" not in url
        assert isinstance(connect_args["ssl"], ssl.SSLContext)

    def test_full_neon_connection_string_end_to_end(self):
        """The exact shape from docs/DEPLOYMENT.md must connect cleanly."""
        url, connect_args = normalize_database_url(
            "postgresql+asyncpg://USER:PASSWORD@ep-xxxx-pooler.eu-central-1.aws.neon.tech"
            "/memberinsight?sslmode=require"
        )
        assert url == (
            "postgresql+asyncpg://USER:PASSWORD@ep-xxxx-pooler.eu-central-1.aws.neon.tech/memberinsight"
        )
        assert isinstance(connect_args["ssl"], ssl.SSLContext)


class TestNonPostgres:
    def test_sqlite_url_passthrough(self):
        url, connect_args = normalize_database_url("sqlite+aiosqlite:///./test.db")
        assert url == "sqlite+aiosqlite:///./test.db"
        assert connect_args == {}
