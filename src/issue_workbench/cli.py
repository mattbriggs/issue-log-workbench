"""CLI entry point using Click."""
from __future__ import annotations

import shutil
from datetime import datetime, timezone
from pathlib import Path

import click
import uvicorn

from issue_workbench.config import settings
from issue_workbench.infrastructure.database import init_db


@click.group()
def main() -> None:
    """Issue Log Workbench CLI.

    Use the sub-commands below to manage the workbench database and server.
    """


@main.command()
@click.option(
    "--host",
    default=None,
    help="Bind host address. Defaults to WORKBENCH_HOST or 127.0.0.1.",
)
@click.option(
    "--port",
    default=None,
    type=int,
    help="TCP port. Defaults to WORKBENCH_PORT or 8000.",
)
@click.option(
    "--reload",
    is_flag=True,
    default=False,
    help="Enable auto-reload on code changes (development mode).",
)
def serve(host: str | None, port: int | None, reload: bool) -> None:
    """Start the workbench web server.

    Initialises the database then launches a Uvicorn ASGI server.
    The server listens on the configured host and port.

    Args:
        host: Bind host override.
        port: TCP port override.
        reload: When True, Uvicorn watches for file changes and restarts.
    """
    init_db()
    effective_host = host or settings.host
    effective_port = port or settings.port
    click.echo(f"Starting Issue Log Workbench on http://{effective_host}:{effective_port}")
    uvicorn.run(
        "issue_workbench.main:app",
        host=effective_host,
        port=effective_port,
        reload=reload,
    )


@main.command("init-db")
def init_db_cmd() -> None:
    """Initialise or migrate the local SQLite database.

    Creates all required tables and the data directory if they do not
    already exist. Safe to run multiple times.
    """
    init_db()
    click.echo("Database initialised successfully.")
    click.echo(f"  Location: {settings.db_path}")


@main.group()
def db():
    """Database management commands (Alembic-backed)."""


@db.command("upgrade")
@click.option("--revision", default="head", help="Target revision (default: head).")
def db_upgrade(revision: str) -> None:
    """Apply pending database migrations up to REVISION."""
    from alembic.config import Config as AlembicConfig
    from alembic import command as alembic_cmd
    cfg = AlembicConfig("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    alembic_cmd.upgrade(cfg, revision)
    click.echo(f"Database upgraded to {revision}.")


@db.command("downgrade")
@click.argument("revision")
def db_downgrade(revision: str) -> None:
    """Revert database migrations to REVISION (e.g. '-1' or '001')."""
    from alembic.config import Config as AlembicConfig
    from alembic import command as alembic_cmd
    cfg = AlembicConfig("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    alembic_cmd.downgrade(cfg, revision)
    click.echo(f"Database downgraded to {revision}.")


@db.command("revision")
@click.option("--message", "-m", required=True, help="Migration message.")
@click.option("--autogenerate", is_flag=True, default=False)
def db_revision(message: str, autogenerate: bool) -> None:
    """Create a new migration revision."""
    from alembic.config import Config as AlembicConfig
    from alembic import command as alembic_cmd
    cfg = AlembicConfig("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    alembic_cmd.revision(cfg, message=message, autogenerate=autogenerate)


@db.command("backup")
@click.option("--dest", default=None, help="Backup destination path.")
def db_backup(dest: str | None) -> None:
    """Create a timestamped backup copy of the SQLite database file."""
    db_path = settings.db_path
    if not db_path.exists():
        click.echo(f"No database found at {db_path}", err=True)
        raise SystemExit(1)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = Path(dest) if dest else db_path.parent / f"workbench_backup_{timestamp}.db"
    shutil.copy2(db_path, backup_path)
    click.echo(f"Database backed up to {backup_path}")


@db.command("status")
def db_status() -> None:
    """Show current migration revision."""
    from alembic.config import Config as AlembicConfig
    from alembic import command as alembic_cmd
    cfg = AlembicConfig("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", settings.database_url)
    alembic_cmd.current(cfg)
