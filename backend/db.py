"""Database connection and session handling."""

import os
from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import Engine, event
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

DEFAULT_DB_PATH = Path(__file__).resolve().parent / "data" / "wordle.db"
# Override with an environment variable, e.g. DATABASE_URL=sqlite:///other.db
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}")


def make_engine(url: str) -> Engine:
    """Create an engine. For SQLite, also make it thread-safe for FastAPI and
    turn on foreign key enforcement (SQLite ignores foreign keys by default)."""
    if not url.startswith("sqlite"):
        return create_engine(url)

    # FastAPI runs sync endpoints in a thread pool; SQLite connections are
    # single-thread by default, so allow them to be used across threads.
    kwargs = {"connect_args": {"check_same_thread": False}}
    if url in ("sqlite://", "sqlite:///:memory:"):
        # In-memory DB (tests): share one connection, or each new
        # connection would see its own empty database.
        kwargs["poolclass"] = StaticPool
    new_engine = create_engine(url, **kwargs)

    @event.listens_for(new_engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _record):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    return new_engine


engine = make_engine(DATABASE_URL)


def create_db_and_tables(target: Engine = engine) -> None:
    """Create the database file (if needed) and any missing tables."""
    if target.url.database == str(DEFAULT_DB_PATH):
        DEFAULT_DB_PATH.parent.mkdir(exist_ok=True)
    import models  # noqa: F401  (registers the table classes with SQLModel)

    SQLModel.metadata.create_all(target)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: one database session per request."""
    with Session(engine) as session:
        yield session
