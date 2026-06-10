"""Application configuration via pydantic-settings."""
import logging
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or a .env file.

    Attributes:
        app_name: Human-readable application name shown in the UI.
        host: TCP host the Uvicorn server binds to.
        port: TCP port the Uvicorn server listens on.
        debug: When True, enables debug logging and Uvicorn auto-reload.
        data_dir: Root directory for the SQLite database and attachments.
        max_attachment_bytes: Maximum allowed upload size in bytes.
        allowed_mime_prefixes: Permitted MIME type prefixes; empty = allow all.
        log_format: Log output format: 'text' or 'json'.
    """

    model_config = SettingsConfigDict(env_prefix="WORKBENCH_", env_file=".env", extra="ignore")

    app_name: str = "Issue Log Workbench"
    host: str = "127.0.0.1"
    port: int = 8000
    debug: bool = False

    data_dir: Path = Path.home() / ".issue_workbench"

    max_attachment_bytes: int = 50 * 1024 * 1024  # 50 MB
    allowed_mime_prefixes: List[str] = Field(default_factory=list)  # empty = allow all
    log_format: str = "text"  # "text" | "json"

    @property
    def db_path(self) -> Path:
        """Absolute path to the SQLite database file.

        Returns:
            Path inside data_dir named workbench.db.
        """
        return self.data_dir / "workbench.db"

    @property
    def database_url(self) -> str:
        """SQLAlchemy-compatible database URL.

        Returns:
            A sqlite:/// URL pointing at db_path.
        """
        return f"sqlite:///{self.db_path}"

    @property
    def attachments_dir(self) -> Path:
        """Directory where uploaded attachment files are stored.

        Returns:
            Path inside data_dir named attachments.
        """
        return self.data_dir / "attachments"

    def ensure_dirs(self) -> None:
        """Create data and attachment directories if they do not exist."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.attachments_dir.mkdir(parents=True, exist_ok=True)


def _configure_logging(log_level: int, log_format: str) -> None:
    if log_format == "json":
        # Minimal JSON line formatter — avoids heavy deps
        class _JsonFormatter(logging.Formatter):
            def format(self, record: logging.LogRecord) -> str:
                import json as _json
                return _json.dumps({
                    "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
                    "level": record.levelname,
                    "logger": record.name,
                    "msg": record.getMessage(),
                })
        handler = logging.StreamHandler()
        handler.setFormatter(_JsonFormatter())
        logging.root.handlers = [handler]
        logging.root.setLevel(log_level)
    else:
        logging.basicConfig(level=log_level, format="%(asctime)s %(name)s %(levelname)s %(message)s")


settings = Settings()
log_level = logging.DEBUG if settings.debug else logging.INFO
_configure_logging(log_level, settings.log_format)
