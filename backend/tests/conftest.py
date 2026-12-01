"""Shared pytest fixtures (pytest loads this file automatically)."""

import pytest
from sqlmodel import Session

from db import create_db_and_tables, make_engine


@pytest.fixture
def session():
    """A fresh, empty in-memory database for each test."""
    engine = make_engine("sqlite://")
    create_db_and_tables(engine)
    with Session(engine) as session:
        yield session
