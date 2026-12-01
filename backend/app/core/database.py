"""Database engine, session factory, declarative Base and the ``get_db`` dependency.

SQLAlchemy 2.0 style: a typed ``DeclarativeBase`` and ``sessionmaker``.
"""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

# ``pool_pre_ping`` checks the connection is alive before use, which avoids
# stale-connection errors with hosted databases like Supabase.
engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    """Shared declarative base that all models inherit from."""


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that yields a DB session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()