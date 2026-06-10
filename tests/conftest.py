"""Shared pytest fixtures."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from issue_workbench.api.dependencies import get_db_session
from issue_workbench.domain.models import Base
from issue_workbench.infrastructure.database import get_db
from issue_workbench.main import app


@pytest.fixture(scope="function")
def db_engine():
    """Create an in-memory SQLite engine for each test function.

    Uses StaticPool so that all connections share the same in-memory
    database, which is required for SQLite :memory: to work with SQLAlchemy.

    Yields:
        A SQLAlchemy Engine with all tables created.
    """
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Provide a database session bound to the in-memory test engine.

    Args:
        db_engine: The in-memory engine fixture.

    Yields:
        An active SQLAlchemy Session.
    """
    Session = sessionmaker(bind=db_engine)
    session = Session()
    yield session
    session.close()


@pytest.fixture(scope="function")
def test_client(db_session):
    """Provide a FastAPI TestClient with the test database session injected.

    Overrides the get_db dependency so all requests use the in-memory
    test database.

    Args:
        db_session: The in-memory session fixture.

    Yields:
        A configured TestClient.
    """

    def override_get_db():
        yield db_session

    # Override both the raw get_db and the get_db_session dependency so that
    # all routes (including web page routes added with Depends) use the
    # in-memory test session.
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_db_session] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.fixture
def sample_csv_path(tmp_path):
    """Create a sample CSV file in a temporary directory.

    Args:
        tmp_path: pytest built-in temporary path fixture.

    Returns:
        Path to the sample CSV file.
    """
    content = (
        "title,category,status,priority,description\n"
        "Login fails,Auth,open,high,Cannot login with valid credentials\n"
        "Slow load,Perf,open,medium,Page takes more than 10 seconds to load\n"
    )
    p = tmp_path / "issues.csv"
    p.write_text(content)
    return p
