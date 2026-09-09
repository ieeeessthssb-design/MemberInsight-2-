import ssl

from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from src.api.config import get_settings

settings = get_settings()


def normalize_database_url(url: str) -> tuple[str, dict]:
    """Adapt a Postgres URL for SQLAlchemy + the asyncpg driver.

    1. Promotes ``postgresql://`` / ``postgres://`` to ``postgresql+asyncpg://``
       (the driver must be explicit with SQLAlchemy's async engine).
    2. Moves Neon-style ``?sslmode=require`` out of the query string. SQLAlchemy
       forwards query params to ``asyncpg.connect()`` as kwargs, and asyncpg
       does not accept ``sslmode`` — it fails with ``TypeError: connect() got
       an unexpected keyword argument 'sslmode'``. The value is translated
       into asyncpg's ``ssl`` connect arg instead.

    Returns ``(url, connect_args)`` for ``create_async_engine``.
    """
    u = make_url(url)
    if not u.drivername.startswith("postgres"):
        return url, {}
    if u.drivername in ("postgres", "postgresql"):
        u = u.set(drivername="postgresql+asyncpg")

    query = dict(u.query)
    connect_args: dict = {}
    # asyncpg rejects libpq-only kwargs: sslmode and channel_binding
    sslmode = query.pop("sslmode", None)
    query.pop("channel_binding", None)
    if sslmode is not None:
        mode = str(sslmode).strip().lower()
        if mode in ("disable", "false"):
            connect_args["ssl"] = False
        else:
            # require / prefer / verify-ca / verify-full -> verified TLS
            connect_args["ssl"] = ssl.create_default_context()
    # .set(query=...) replaces the whole query dict (merge would keep sslmode);
    # render_as_string(hide_password=False) avoids masking the password as ***
    return u.set(query=query).render_as_string(hide_password=False), connect_args


_ENGINE_URL, _ENGINE_CONNECT_ARGS = normalize_database_url(settings.DATABASE_URL)

engine = create_async_engine(
    _ENGINE_URL,
    echo=settings.DATABASE_ECHO,
    future=True,
    connect_args=_ENGINE_CONNECT_ARGS,
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


class Base(DeclarativeBase):
    """Base class for all ORM models."""
    pass
