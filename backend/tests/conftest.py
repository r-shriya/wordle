"""Shared pytest fixtures (pytest loads this file automatically)."""

import os

# Must be set before db.py is imported, so tests never touch the real database file.
os.environ["DATABASE_URL"] = "sqlite://"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlmodel import Session  # noqa: E402

from db import create_db_and_tables, get_session, make_engine  # noqa: E402
from main import app  # noqa: E402


@pytest.fixture
def session():
    """A fresh, empty in-memory database for each test."""
    engine = make_engine("sqlite://")
    create_db_and_tables(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(session):
    """An HTTP client for the app, wired to the test's in-memory database."""
    app.dependency_overrides[get_session] = lambda: session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
