from functools import lru_cache
from typing import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings


@lru_cache
def get_engine() -> Engine:
    """Lazily create the SQLAlchemy engine on first use.

    Building the engine on demand (instead of at import time) keeps importing
    the app free of database side effects and driver imports, which makes the
    code easier to test and avoids requiring the Postgres driver in test runs.
    """
    return create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,  # reconnects on stale connections
        pool_size=10,
        max_overflow=20,
    )


@lru_cache
def get_session_local() -> sessionmaker:
    return sessionmaker(autocommit=False, autoflush=False, bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency that provides a database session per request."""
    db = get_session_local()()
    try:
        yield db
    finally:
        db.close()
