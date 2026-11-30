"""Database connection and session handling."""

import os
from collections.abc import Iterator
from pathlib import Path

from sqlmodel import Session, SQLModel, create_engine

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "wordle.db"
# Override with an environment variable, e.g. DATABASE_URL=sqlite:///other.db
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}")

# FastAPI runs sync endpoints in a thread pool; SQLite connections are
# single-thread by default, so allow them to be used across threads.
_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args)


def create_db_and_tables() -> None:
    """Create the database file (if needed) and any missing tables."""
    if DATABASE_URL == f"sqlite:///{DEFAULT_DB_PATH}":
        DEFAULT_DB_PATH.parent.mkdir(exist_ok=True)
    import models  # noqa: F401  (registers the table classes with SQLModel)

    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one database session per request."""
    with Session(engine) as session:
        yield session
