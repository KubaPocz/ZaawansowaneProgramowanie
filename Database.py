from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# Adres bazy ze zmiennej środowiskowej -> łatwe przepinanie (testy: sqlite:///:memory:)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///movies.db")

engine = create_engine(DATABASE_URL, echo=False)


@event.listens_for(Engine, "connect")
def _enable_sqlite_fk(dbapi_connection, _):
    # SQLite domyślnie nie egzekwuje kluczy obcych
    if DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


@contextmanager
def session_scope() -> Iterator[Session]:
    """with session_scope() as s: ..."""
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def get_session() -> Iterator[Session]:
    """Dependency do FastAPI: Depends(get_session)."""
    with session_scope() as session:
        yield session


def init_db() -> None:
    # importy rejestrują tabele w Base.metadata
    import Models.Movie, Models.Link, Models.Rating, Models.Tag  # noqa: F401

    Base.metadata.create_all(engine)