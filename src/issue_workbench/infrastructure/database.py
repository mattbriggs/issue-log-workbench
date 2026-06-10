"""SQLAlchemy engine and session factory."""
import logging
from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from issue_workbench.config import settings
from issue_workbench.domain.models import Base

logger = logging.getLogger(__name__)


def _enable_wal(dbapi_conn, connection_record) -> None:  # noqa: ANN001
    """Enable WAL mode and foreign keys on each new SQLite connection.

    Args:
        dbapi_conn: The raw DBAPI connection object.
        connection_record: SQLAlchemy connection pool record (unused).
    """
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


def build_engine(database_url: str | None = None):
    """Construct a SQLAlchemy engine for the given (or configured) database URL.

    Args:
        database_url: Optional override URL. Defaults to settings.database_url.

    Returns:
        A configured SQLAlchemy Engine instance.
    """
    url = database_url or settings.database_url
    logger.debug("Building SQLAlchemy engine for %s", url)
    engine = create_engine(url, connect_args={"check_same_thread": False})
    event.listen(engine, "connect", _enable_wal)
    return engine


engine = build_engine()
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)


def init_db() -> None:
    """Create all tables if they do not already exist.

    Also ensures that the data and attachments directories are created.
    """
    settings.ensure_dirs()
    logger.info("Initialising database at %s", settings.db_path)
    Base.metadata.create_all(bind=engine)
    logger.info("Database initialised successfully.")


def get_db() -> Generator[Session, None, None]:
    """Yield a database session and ensure it is closed after use.

    Yields:
        An active SQLAlchemy Session.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
